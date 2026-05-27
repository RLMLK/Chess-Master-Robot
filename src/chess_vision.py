import cv2
import numpy as np
import chess
import chess.engine
import os
import time


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_PATH = os.path.join(BASE_DIR, "engine", "stockfish-windows-x86-64-avx2.exe")
MOVE_FILE_PATH = os.path.join(BASE_DIR, "next_move.txt")

#initialize engine and board
try:
    engine = chess.engine.SimpleEngine.popen_uci(ENGINE_PATH)
except FileNotFoundError:
    print(f"Error: Stockfish engine not found at {ENGINE_PATH}. Please check your setup.")
    engine = None

board = chess.Board()

#Chess board instialization
columns = ['a','b','c','d','e','f','g','h']
rows = [str(i) for i in range(1,9)]
user_pos_dict = {}
for col in columns:
    for row in rows:
        pos = col + row
        user_pos_dict[pos] = " "  # par défaut vide

#User Pieces (white)
user_pos_dict.update({
    "a1":"r", "b1":"n", "c1":"b", "d1":"q", "e1":"k", "f1":"b", "g1":"n", "h1":"r",
    "a2":"p", "b2":"p", "c2":"p", "d2":"p", "e2":"p", "f2":"p", "g2":"p", "h2":"p"
})
# Robot Pieces (black)
user_pos_dict.update({
    "a8":"R", "b8":"N", "c8":"B", "d8":"Q", "e8":"K", "f8":"B", "g8":"N", "h8":"R",
    "a7":"P", "b7":"P", "c7":"P", "d7":"P", "e7":"P", "f7":"P", "g7":"P", "h7":"P"
})

# Perspective transformation coordinates (Should be calibrated per setup)
src_points = np.array([
    [145, 160],
    [300, 106],
    [299, 260],
    [147, 261]
], dtype="float32")

def capture_image(cam_index=0):
    cap = cv2.VideoCapture(cam_index)
    if not cap.isOpened():
        print("Error: Camera could not be opened.")
        return None
    print("Camera opened. Press SPACE to capture image.")
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Cpature error.")
            break

        cv2.imshow("Camera View", frame)

        if cv2.waitKey(1) == 32:
            cap.release()
            cv2.destroyAllWindows()
            return frame
        
    cap.release()
    cv2.destroyAllWindows()
    return None


def warp_image(img, src_points):
    dst = np.array([[0, 0], [640, 0], [640, 640], [0, 640]], dtype="float32")
    M = cv2.getPerspectiveTransform(src_points, dst)
    warped = cv2.warpPerspective(img, M, (640, 640))
    return warped

def draw_grid(img):
    cell_size = 640 // 8
    columns = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
    for row in range(8):
        for col in range(8):
            x1 = col * cell_size
            y1 = row * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size
            cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 1)
            coord = columns[col] + str(8 - row)
            cv2.putText(img, coord, (x1 + 5, y1 + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    return img

def comparer_images(warped_before, warped_after):
    gray_before = cv2.cvtColor(warped_before, cv2.COLOR_BGR2GRAY)
    gray_after = cv2.cvtColor(warped_after, cv2.COLOR_BGR2GRAY)
    diff = cv2.absdiff(gray_before, gray_after)
    _, diff_thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)

    cell_size = 640 // 8
    columns = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
    diffs = []
    for row in range(8):
        for col in range(8):
            x1 = col * cell_size
            y1 = row * cell_size
            cell = diff_thresh[y1:y1+cell_size, x1:x1+cell_size]
            score = np.sum(cell) / 255
            diffs.append((score, columns[col] + str(8 - row)))

    diffs.sort(reverse=True)

    if len(diffs) >= 2:
        source = diffs[0][1]

        dest = diffs[1][1]
        nature, source, dest =detect_move_nature(source,dest , user_pos_dict)
        if nature=="invalid":
            print("Invalid move detected by vision process.")
            return
        else :
            detected_move = source + dest
            #print(f" Coup détecté : {detected_move}")
            play_move_and_get_response(detected_move)

    else:
        print("Not enough visual changes detected")

    cv2.imshow("Difference Map", diff_thresh)
    cv2.imwrite("diff.jpg", diff_thresh)

def play_move_and_get_response(detected_move):
    try:
        if chess.Move.from_uci(detected_move) in board.legal_moves:
            board.push_uci(detected_move)
            print(f"Human played: {detected_move}")
            result = engine.play(board, chess.engine.Limit(time=0.1))
            robot_coup = result.move.uci()
            print(f"Robot engine chooses: {robot_coup}")
            board.push(result.move)

            
            src = robot_coup[:2]
            dst = robot_coup[2:]
            user_pos_dict[dst] = user_pos_dict[src]
            user_pos_dict[src] = " "
            
            file_robot_move = str(src+"-"+dst)


            #Write the robot's next move into the file
            write_next_move(file_robot_move)

            #vérifie echec apres le coup du robot
            if board.is_check():
                print("Check!")

            if board.is_checkmate():
                print("Checkmate! Game Over.")
            elif board.is_stalemate():
                print("Stalemate!")

            return robot_coup
        else:
            print(f"Move {detected_move} is illegal on the current board.")
            return None
    except Exception as e:
        print(f"Error handling game logic: {e}")
        return None
    
def detect_move_nature(source,dest , user_pos_dict) :
    #Invert if the coordinates order from detection is flipped
    if user_pos_dict[source]==" " or user_pos_dict[source].isupper() or user_pos_dict[dest].islower():
        temp =source
        source = dest
        dest = temp

    #if source is the user piece
    if user_pos_dict[source]!=" " and user_pos_dict[source].islower() : 
        #cas 1 (cas de base)
        if user_pos_dict[dest] == " ": #a modifier i think depends on how you want to handle the case where the destination is empty
            print(f"Déplacement de {user_pos_dict[source]} de {source} à {dest}")
            user_pos_dict[dest] = user_pos_dict[source]
            user_pos_dict[source] = " "
            return "Déplacement", source, dest
        elif user_pos_dict[dest] != " ":
            #cas 2 (case de destination occupée par une pièce adverse) to eat 
            if user_pos_dict[dest].isupper() :
                print(f"Prise de {user_pos_dict[dest]} en {dest}")
                user_pos_dict[dest] = user_pos_dict[source]
                user_pos_dict[source] = " "
                return "capture", source, dest
            else :
                return "invalide" , source, dest
    else :
        return "invalide" , source, dest

def is_file_empty(file_path):
    if not os.path.exists(file_path):
        return True
    return os.stat(file_path).st_size == 0

def write_next_move(move):
    with open("next_move.txt", "w") as f:
        f.write(move)
    print(f"Successfully wrote robot move '{move}' to sync file.")

def main():
    cam_index = 0

   
    while True:
        if not is_file_empty("next_move.txt"):
            print("Waiting: The robot arm has not executed its move yet...")
            time.sleep(1)
            continue
        print("\n--- Capturing frame BEFORE move ---")
        img_before = capture_image(cam_index)
        if img_before is None:
            break
        warped_before = warp_image(img_before, src_points)
        draw_grid(warped_before)

        print("Make your move on the board, then press space on the next window.")
        img_after = capture_image(cam_index)
        if img_after is None:
            break
        warped_after = warp_image(img_after, src_points)
        draw_grid(warped_after)

        comparer_images(warped_before, warped_after)

        print("Press ESC to quit, any other key to continue the loop.")

        if cv2.waitKey(0) == 27:
            break
        else :
           continue

    cv2.destroyAllWindows()
    engine.quit()

if __name__ == "__main__":
    main()
