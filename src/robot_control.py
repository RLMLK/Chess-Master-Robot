# Created by Hugo Nolte for course PA1414 - DoBot Magician Project
# 2019
# Enhanced with chess move functionality and robust file clearing

import threading
import DoBotArm as Dbt
import time
import os
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


# Chess board coordinate mapping (8x8 board)
# Adjust these coordinates based on your actual board setup
CHESS_COORDINATES = {
    'a1': (160, 150), 'b1': (175, 150), 'c1': (200, 150), 'd1': (225, 150),
    'e1': (170, 150), 'f1': (275, 150), 'g1': (300, 65), 'h1': (325, 90),
    'a2': (310, -80), 'b2': (310, -55), 'c2': (310, -30), 'd2': (310, -3),
    'e2': (310, 18), 'f2': (310, 41), 'g2': (310, 65), 'h2': (310, 90),
    'a3': (290, -80), 'b3': (290, -55), 'c3': (290, -30), 'd3': (290, -3),
    'e3': (290, 18), 'f3': (290, 41), 'g3': (290, 65), 'h3': (290, 90),
    'a4': (265, -80), 'b4': (265, -55), 'c4': (265, -30), 'd4': (265, -3),
    'e4': (265, 18), 'f4': (265, 41), 'g4': (265, 65), 'h4': (265, 90),
    'a5': (243, -80), 'b5': (243, -55), 'c5': (243, -30), 'd5': (243, -3),
    'e5': (243, 18), 'f5': (243, 41), 'g5': (243, 65), 'h5': (243, 90),
    'a6': (218, -80), 'b6': (218, -55), 'c6': (218, -30), 'd6': (218, -3),
    'e6': (218, 18), 'f6': (218, 41), 'g6': (218, 65), 'h6': (218, 90),
    'a7': (195, -80), 'b7': (195, -55), 'c7': (195, -30), 'd7': (195, -3),
    'e7': (195, 18), 'f7': (195, 41), 'g7': (195, 65), 'h7': (195, 90),
    'a8': (170, -80), 'b8': (170, -55), 'c8': (170, -30), 'd8': (170, -3),
    'e8': (170, 18), 'f8': (170, 41), 'g8': (170, 65), 'h8': (170, 90)
}
# Configuration constants
PICK_HEIGHT = -33  # Height to go down for picking pieces
SAFE_HEIGHT = 50  # Safe height for moving between positions
WAITING_POSITION = (250, 0)  # Position outside the board to wait

# File monitoring configuration
MOVE_FILE = "next_move.txt"  # File to monitor for moves
file_monitor_running = False  # Global flag to control file monitoring


def clear_file_content(file_path):
    """
    Safely clear the content of a file with multiple retry attempts
    
    Args:
        file_path (str): Path to the file to clear
        
    Returns:
        bool: True if file was cleared successfully, False otherwise
    """
    max_retries = 3
    retry_delay = 0.5  # seconds
    
    for attempt in range(max_retries):
        try:
            # Method 1: Truncate file
            with open(file_path, 'w') as f:
                f.truncate(0)
                f.flush()  # Ensure write is committed
                os.fsync(f.fileno())  # Force write to disk
        
            # Verify the file is actually empty
            time.sleep(0.1)  # Brief pause to ensure OS has updated
            with open(file_path, 'r') as f:
                verification = f.read()
            
            if len(verification) == 0:
                print("DEBUG: File '{}' cleared successfully (attempt {})".format(file_path, attempt + 1))
                return True
            else:
                print("WARNING: File still contains data after clear attempt {}: '{}'".format(
                    attempt + 1, verification[:50]))
                
        except PermissionError as e:
            print("ERROR: Permission denied clearing file '{}' (attempt {}): {}".format(
                file_path, attempt + 1, str(e)))
        except IOError as e:
            print("ERROR: I/O error clearing file '{}' (attempt {}): {}".format(
                file_path, attempt + 1, str(e)))
        except Exception as e:
            print("ERROR: Unexpected error clearing file '{}' (attempt {}): {}".format(
                file_path, attempt + 1, str(e)))
        
        # Wait before retry
        if attempt < max_retries - 1:
            print("Retrying file clear in {} seconds...".format(retry_delay))
            time.sleep(retry_delay)
    
    print("ERROR: Failed to clear file '{}' after {} attempts".format(file_path, max_retries))
    return False


def take_to_wait(square):
    """
    Take a piece from the specified square and move it to the waiting position

    Args:
        square (str): Chess square to take piece from (e.g., 'h6')

    Returns:
        bool: True if move executed successfully, False otherwise
    """
    try:
        # Initialize the robot
        homeX, homeY, homeZ = 250, 0, 50
        ctrlBot = Dbt.DoBotArm(homeX, homeY, homeZ)

        # Validate square exists in our coordinate mapping
        if square not in CHESS_COORDINATES:
            print("Error: Invalid square '{}'".format(square))
            return False

        # Get coordinates for the square
        x, y = CHESS_COORDINATES[square]

        print("Taking piece from {} to waiting position".format(square))

        # Step 1: Move to the square
        print("Moving to {}...".format(square))
        ctrlBot.moveArmXY(x, y)

        # Step 2: Go down to pick height
        print("Going down to pick height...")
        ctrlBot.pickToggle(PICK_HEIGHT)

        # Step 3: Activate suction cup to grab the piece
        print("Activating suction cup...")
        ctrlBot.toggleSuction()
        time.sleep(5)

        # Step 4: Go up to safe height
        print("Lifting piece...")
        ctrlBot.pickToggle(SAFE_HEIGHT)

        # Step 5: Move to waiting position
        print("Moving to waiting position...")
        ctrlBot.moveArmXY(275, 150)

        # Step 6: Go down to place height
        print("Going down to place height...")
        ctrlBot.pickToggle(PICK_HEIGHT)

        # Step 7: Deactivate suction cup to release the piece
        print("Releasing piece...")
        ctrlBot.toggleSuction()

        # Step 8: Go up to safe height
        print("Moving up...")
        ctrlBot.pickToggle(SAFE_HEIGHT)

        print("Piece from {} moved to waiting position successfully!".format(square))
        return True

    except Exception as e:
        print("Error taking piece from {}: {}".format(square, str(e)))
        return False


def chess_move(move_notation):
    """
    Execute a chess move using standard notation (e.g., 'e2-e4')

    Args:
        move_notation (str): Chess move in format 'from_square-to_square' (e.g., 'e2-e4')

    Returns:
        bool: True if move executed successfully, False otherwise
    """
    try:
        # Initialize the robot
        homeX, homeY, homeZ = 250, 0, 50
        ctrlBot = Dbt.DoBotArm(homeX, homeY, homeZ)

        # Parse the move notation
        if '-' not in move_notation:
            print("Error: Invalid move notation '{}'. Use format 'e2-e4'".format(move_notation))
            return False

        from_square, to_square = move_notation.lower().split('-')

        # Validate squares exist in our coordinate mapping
        if from_square not in CHESS_COORDINATES:
            print("Error: Invalid square '{}'".format(from_square))
            return False
        if to_square not in CHESS_COORDINATES:
            print("Error: Invalid square '{}'".format(to_square))
            return False

        # Get coordinates for source and destination squares
        from_x, from_y = CHESS_COORDINATES[from_square]
        to_x, to_y = CHESS_COORDINATES[to_square]

        print("Executing move: {}".format(move_notation))
        print("Moving from {} ({}, {}) to {} ({}, {})".format(
            from_square, from_x, from_y, to_square, to_x, to_y))

        # Step 1: Move to the source square (from_square)
        print("Moving to {}...".format(from_square))
        ctrlBot.moveArmXY(from_x, from_y)

        # Step 2: Go down to pick height
        print("Going down to pick height...")
        ctrlBot.pickToggle(PICK_HEIGHT)

        # Step 3: Activate suction cup to grab the piece
        print("Activating suction cup...")
        ctrlBot.toggleSuction()
        time.sleep(5)
        # Step 4: Go up to safe height
        print("Lifting piece...")
        ctrlBot.pickToggle(SAFE_HEIGHT)

        # Step 5: Move to destination square (to_square)
        print("Moving to {}...".format(to_square))
        ctrlBot.moveArmXY(to_x, to_y)

        # Step 6: Go down to place height
        print("Going down to place height...")
        ctrlBot.pickToggle(PICK_HEIGHT)

        # Step 7: Deactivate suction cup to release the piece
        print("Releasing piece...")
        ctrlBot.toggleSuction()

        # Step 8: Go up to safe height
        print("Moving up...")
        ctrlBot.pickToggle(SAFE_HEIGHT)

        # Step 9: Move to waiting position outside the board
        print("Moving to waiting position...")
        ctrlBot.moveArmXY(WAITING_POSITION[0], WAITING_POSITION[1])

        print("Move {} completed successfully!".format(move_notation))
        return True

    except Exception as e:
        print("Error executing move {}: {}".format(move_notation, str(e)))
        return False


def read_move_from_file():
    """
    Read move from the monitoring file and clear the file after reading

    Returns:
        str: Move notation if found, None if file is empty or doesn't exist
    """
    try:
        # Check if file exists
        if not os.path.exists(MOVE_FILE):
            print("DEBUG: Move file '{}' does not exist".format(MOVE_FILE))
            return None

        # Get file information
        file_stats = os.stat(MOVE_FILE)
        file_size = file_stats.st_size
        file_modified = file_stats.st_mtime

        print("DEBUG: File '{}' found - Size: {} bytes, Last modified: {}".format(
            MOVE_FILE, file_size, time.ctime(file_modified)))

        # Check if file is empty before trying to read
        if file_size == 0:
            print("DEBUG: File '{}' is empty (0 bytes)".format(MOVE_FILE))
            return None

        # Try to read the file
        with open(MOVE_FILE, 'r') as f:
            content = f.read().strip()

        print("DEBUG: File content read: '{}'".format(content if content else "(empty after strip)"))

        if content:
            print("DEBUG: Move found: '{}'".format(content))
            
            # Clear the file after reading using the robust clear function
            print("DEBUG: Attempting to clear file '{}'...".format(MOVE_FILE))
            clear_success = clear_file_content(MOVE_FILE)
            
            if clear_success:
                print("DEBUG: File successfully cleared and verified empty")
            else:
                print("WARNING: File clear operation reported issues")
                print("WARNING: The file may still contain data - check manually if needed")
            
            return content
        else:
            print("DEBUG: File contains only whitespace or is effectively empty")
            return None

    except PermissionError as e:
        print("ERROR: Access denied to file '{}': {}".format(MOVE_FILE, str(e)))
        print("ERROR: Check if the file is opened in another program or check permissions")
        return None
    except FileNotFoundError as e:
        print("ERROR: File not found '{}': {}".format(MOVE_FILE, str(e)))
        return None
    except IOError as e:
        print("ERROR: I/O error reading file '{}': {}".format(MOVE_FILE, str(e)))
        print("ERROR: File may be corrupted or locked by another process")
        return None
    except OSError as e:
        print("ERROR: OS error accessing file '{}': {}".format(MOVE_FILE, str(e)))
        print("ERROR: Check if the path is valid and accessible")
        return None
    except Exception as e:
        print("ERROR: Unexpected error reading move file '{}': {}".format(MOVE_FILE, str(e)))
        print("ERROR: Error type: {}".format(type(e).__name__))
        return None


def file_monitor_worker():
    """
    Worker function for file monitoring thread
    """
    global file_monitor_running

    print("File monitor started. Checking '{}' every 30 seconds...".format(MOVE_FILE))
    print("Press Ctrl+C or enter 'q' to stop monitoring")

    cycle_count = 0

    while file_monitor_running:
        try:
            cycle_count += 1
            current_time = time.strftime("%Y-%m-%d %H:%M:%S")
            print("\n--- Monitor Cycle {} at {} ---".format(cycle_count, current_time))
            print("Checking file: '{}'".format(os.path.abspath(MOVE_FILE)))

            move = read_move_from_file()
            if move:
                print("\n MOVE FOUND IN FILE: {} ".format(move))

                # Handle special "TAKE to WAIT" moves
                if move.upper().startswith("TAKE") and "TO WAIT" in move.upper():
                    # Extract the square from "TAKE h6 TO WAIT"
                    parts = move.split()
                    if len(parts) >= 2:
                        square = parts[1]
                        print("Executing TAKE command for square: {}".format(square))
                        success = take_to_wait(square)
                        if success:
                            print(" Successfully executed: {}".format(move))
                        else:
                            print(" Failed to execute: {}".format(move))
                    else:
                        print(" Error: Invalid TAKE command format: {}".format(move))
                        print("Expected format: 'TAKE h6 TO WAIT'")
                else:
                    # Regular chess move
                    print("Executing regular chess move: {}".format(move))
                    success = chess_move(move)
                    if success:
                        print(" Successfully executed move: {}".format(move))
                    else:
                        print(" Failed to execute move: {}".format(move))

            else:
                print("No move found in file (file empty, missing, or access denied)")

            # Wait 30 seconds before checking again
            print("Waiting 30 seconds until next check...")
            for i in range(30):
                if not file_monitor_running:
                    break
                time.sleep(1)

        except KeyboardInterrupt:
            print("\nFile monitoring interrupted by user")
            break
        except Exception as e:
            print("ERROR in file monitor: {}".format(str(e)))
            print("ERROR type: {}".format(type(e).__name__))
            print("Continuing monitoring in 30 seconds...")
            for i in range(30):
                if not file_monitor_running:
                    break
                time.sleep(1)

    print("File monitoring stopped.")


def file_monitor_mode():
    """
    Start file monitoring mode with user interaction
    """
    global file_monitor_running

    print("\n--- File Monitor Mode ---")
    print("This mode will monitor the file '{}' every 30 seconds".format(MOVE_FILE))
    print("Another script can write moves to this file in format 'h2-h4'")
    print("Special commands like 'TAKE h5 TO WAIT' are also supported")
    print("Type 'q' to stop monitoring and return to main menu")

    # Get absolute path for better debugging
    abs_path = os.path.abspath(MOVE_FILE)
    print("\nFile monitoring details:")
    print("- Target file: {}".format(abs_path))
    print("- Current directory: {}".format(os.getcwd()))

    # Create the file if it doesn't exist
    try:
        if not os.path.exists(MOVE_FILE):
            with open(MOVE_FILE, 'w') as f:
                f.write('')
            print(" Created monitoring file: {}".format(MOVE_FILE))
        else:
            # Check if we can read/write the existing file
            try:
                with open(MOVE_FILE, 'r') as f:
                    current_content = f.read()
                print(" File exists and is readable")
                if current_content.strip():
                    print("  File contains data: '{}'".format(current_content.strip()))
                    print("This content will be processed on first check")
                else:
                    print(" File is empty and ready for monitoring")

                # Test write access
                with open(MOVE_FILE, 'a') as f:
                    pass  # Just test opening for append
                print(" File has write access")

            except PermissionError:
                print(" ERROR: No permission to access file")
                print("Make sure the file is not open in another program")
                return
            except Exception as e:
                print(" ERROR: Cannot access file: {}".format(str(e)))
                return

    except PermissionError:
        print(" ERROR: Cannot create file - permission denied")
        print("Check if you have write permissions in directory: {}".format(os.path.dirname(abs_path)))
        return
    except Exception as e:
        print(" ERROR creating file: {}".format(str(e)))
        return

    print("\n Starting file monitor...")
    print("The monitor will show detailed information about each check")

    # Start the monitoring thread
    file_monitor_running = True
    monitor_thread = threading.Thread(target=file_monitor_worker)
    monitor_thread.daemon = True
    monitor_thread.start()

    # Wait for user input to stop
    try:
        while file_monitor_running:
            user_input = input("")
            if user_input.lower().strip() == 'q':
                file_monitor_running = False
                print("Stopping file monitor...")
                break
    except KeyboardInterrupt:
        file_monitor_running = False
        print("\n Stopping file monitor...")


def execute_move_sequence():
    """
    Execute the specific sequence of chess moves provided
    """
    moves = [
        "d7-d6",
        "g8-f6",
        "g7-g6",
        "f8-g7",
        "e8-g8",
        "c7-c6",
        "b8-d7",
        "b7-b5",
        "b5-b4",
        "a7-a5",
        "h7-h5",
        "TAKE h5 TO WAIT",
        "g6-h5",
        "d7-f6",
        "f6-d5",
        "b6-d5",
        "TAKE h3 TO WAIT",
        "c8-h3",
        "d8-d7",
        "c6-d5",
        "d5-b6",
        "c7-c5",
        "TAKE f5 TO WAIT",
        "d7-f5",
        "g7-e5",
        "f5-f2",
        "f8-f2",
        "g8-h8",
        "e5-f6",
        "f6-f6",
        "f6-f2",
        "g8-g8"
    ]

    print("\n=== Executing Chess Move Sequence ===")
    print("Total moves to execute: {}".format(len(moves)))

    for i, move in enumerate(moves, 1):
        print("\n--- Move {}: {} ---".format(i, move))

        # Handle special "TAKE to WAIT" moves
        if move.startswith("TAKE") and "TO WAIT" in move:
            # Extract the square from "TAKE h6 TO WAIT"
            square = move.split()[1]
            success = take_to_wait(square)
        else:
            # Regular chess move
            success = chess_move(move)

        if not success:
            print("Failed to execute move {}. Stopping sequence.".format(move))
            return False

        # Wait 30 seconds for the other player to make their move
        print("Waiting 30 seconds for opponent's move...")
        time.sleep(1)

    print("\n=== All moves completed successfully! ===")
    return True


def chess_mode():
    """
    Interactive chess mode for executing moves
    """
    print("\n---Chess Mode---")
    print("Enter moves in standard notation (e.g., 'e2-e4')")
    print("Type 'sequence' to execute the predefined move sequence")
    print("Type 'q' to exit chess mode")
    print("Type 'help' for examples")

    while True:
        move_input = input("Chess move: ").strip()

        if move_input.lower() == 'q':
            print("Exiting chess mode...")
            break
        elif move_input.lower() == 'sequence':
            execute_move_sequence()
        elif move_input.lower() == 'help':
            print("\nExamples of valid moves:")
            print("  e2-e4  (pawn from e2 to e4)")
            print("  g1-f3  (knight from g1 to f3)")
            print("  b1-c3  (knight from b1 to c3)")
            print("  a2-a4  (pawn from a2 to a4)")
            print("  sequence  (execute the full predefined sequence)")
            continue
        elif move_input == '':
            continue
        else:
            chess_move(move_input)
            print()  # Add blank line for readability


def calibrate_board():
    """
    Helper function to calibrate board positions
    """
    print("\n---Board Calibration Mode---")
    print("This will help you calibrate the chess board positions")
    print("Enter a square (e.g., 'e4') to move to that position")
    print("Type 'q' to exit calibration mode")

    homeX, homeY, homeZ = 250, 0, 50
    ctrlBot = Dbt.DoBotArm(homeX, homeY, homeZ)

    while True:
        square_input = input("Square to test: ").strip().lower()

        if square_input == 'q':
            print("Exiting calibration mode...")
            break
        elif square_input in CHESS_COORDINATES:
            x, y = CHESS_COORDINATES[square_input]
            print("Moving to {} at coordinates ({}, {})".format(square_input, x, y))
            ctrlBot.moveArmXY(x, y)
        else:
            print("Invalid square '{}'. Use format like 'e4'".format(square_input))


# Example of bundling functions
def functions():
    homeX, homeY, homeZ = 250, 0, 50
    ctrlBot = Dbt.DoBotArm(homeX, homeY, homeZ)  # Create DoBot Class Object with home position x,y,z
    ctrlBot.moveArmXY(250, 100)
    ctrlBot.pickToggle(-40)
    ctrlBot.toggleSuction()
    ctrlBot.pickToggle(-40)
    ctrlBot.moveHome()
    ctrlBot.pickToggle(-40)
    ctrlBot.toggleSuction()
    ctrlBot.pickToggle(-40)


# An example combining the functions into a manual control mode
def manualMode():
    homeX, homeY, homeZ = 250, 0, 50
    ctrlBot = Dbt.DoBotArm(homeX, homeY, homeZ)  # Create DoBot Class Object with home position x,y,z

    print("---Manual Mode---")
    print("move to move to location")
    print("pick - toggles picking at certain height")
    print("suct - toggles suction on and off")
    print("q - exit manual mode")
    while True:
        inputCoords = input("$ ").split(",")
        if (inputCoords[0] == "move"):
            x = int(inputCoords[1])
            y = int(inputCoords[2])
            ctrlBot.moveArmXY(x, y)
        elif (inputCoords[0] == "pick"):
            height = int(inputCoords[1])
            ctrlBot.pickToggle(height)
        elif (inputCoords[0] == "suct"):
            ctrlBot.toggleSuction()
        elif (inputCoords[0] == "q"):
            break
        else:
            print("Unrecognized command")


def main_menu():
    """
    Main menu for selecting different modes
    """
    print("\n=== DoBot Chess Controller ===")
    print("1. Chess Mode - Execute chess moves")
    print("2. Manual Mode - Manual control")
    print("3. Calibrate Board - Test board positions")
    print("4. Execute Move Sequence - Run predefined sequence")
    print("5. File Monitor Mode - Monitor file for moves every 30s")
    print("6. Exit")

    while True:
        choice = input("\nSelect mode (1-6): ").strip()

        if choice == '1':
            chess_mode()
        elif choice == '2':
            manualMode()
        elif choice == '3':
            calibrate_board()
        elif choice == '4':
            execute_move_sequence()
        elif choice == '5':
            file_monitor_mode()
        elif choice == '6':
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please select 1-6.")


# --Main Program--
def main():
    main_menu()


if __name__ == "__main__":
    main()