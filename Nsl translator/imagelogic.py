# imagelogic.py
from collections import deque
import cv2
import os
import threading
import time
import numpy as np
import nltk
import sys # ADD THIS LINE FOR sys.exit()

try:
    nltk.data.find('tokenizers/punkt')
except nltk.downloader.DownloadError:
    print("NLTK 'punkt' tokenizer not found. Downloading...")
    nltk.download('punkt')
    print("NLTK 'punkt' tokenizer downloaded.")

class SignImageLogic:
    def __init__(self, dataset_image_root_folder, sign_display_duration=0.6):
        """
        Initializes the SignImageLogic to load images from a dataset structure.

        Args:
            dataset_image_root_folder (str): The path to the directory containing
                                            subfolders for each letter (e.g., '0', '1', '2'...).
                                            This should point to "Plain Background" or "Random Background".
            sign_display_duration (float): How long each sign image is displayed (in seconds).
        """
        self.dataset_image_root_folder = dataset_image_root_folder
        self.sign_display_duration = sign_display_duration
        self.sign_images = {}  # Dictionary to store loaded sign images
        self.animation_queue = deque() # Queue for images to display
        self.current_sign_image = None # The image currently being displayed
        self.last_display_time = 0     # Timestamp of when the last sign was shown
        self.display_thread = None     # Thread for image sequencing
        self.stop_display_event = threading.Event() # Event to signal display thread to stop

        # --- ENGLISH ALPHABET TO NEPALI CHARACTER FOLDER MAPPING ---
        self.english_to_npl_folder_map = {
            'a': '0', 'b': '1', 'c': '2', 'd': '3', 'e': '4',
            'f': '5', 'g': '6', 'h': '7', 'i': '8', 'j': '9',
            'k': '10', 'l': '11', 'm': '12', 'n': '13', 'o': '14',
            'p': '15', 'q': '16', 'r': '17', 's': '18', 't': '19',
            'u': '20', 'v': '21', 'w': '22', 'x': '23', 'y': '24',
            'z': '25',
            ' ': 'idle' # Special key for idle state, will look for 'idle.png'
        }
        # --- END MAPPING ---

        self._load_sign_images_from_dataset()

    def _load_sign_images_from_dataset(self):
        """
        Loads one image for each English letter from the specified dataset folder structure.
        Assumes structure like: dataset_root/0/img.png, dataset_root/1/img.png, etc.
        It prioritizes the first image found in each folder.
        """
        print(f"LOADING IMAGES: Starting from {self.dataset_image_root_folder}...")
        if not os.path.exists(self.dataset_image_root_folder):
            print(f"FATAL ERROR: Dataset image root folder NOT FOUND at '{self.dataset_image_root_folder}'. Please correct the path.")
            sys.exit(1) # Exit if the root folder doesn't exist

        # Load idle.png first - it's crucial
        idle_filepath = os.path.join(self.dataset_image_root_folder, "idle.png")
        if os.path.exists(idle_filepath):
            img = cv2.imread(idle_filepath, cv2.IMREAD_UNCHANGED)
            if img is None:
                print(f"FATAL ERROR: Failed to load idle.png from {idle_filepath}. File might be corrupted or not a valid image. Program will exit.")
                sys.exit(1) # Exit if idle.png can't be read
            else:
                print(f"SUCCESS: Loaded idle.png. Shape: {img.shape}, Dtype: {img.dtype}")
                if img.ndim == 2: # Grayscale
                    self.sign_images[' '] = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
                elif img.shape[2] == 4: # RGBA
                    self.sign_images[' '] = img
                else: # BGR
                    self.sign_images[' '] = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        else:
            print(f"FATAL ERROR: 'idle.png' NOT FOUND at {idle_filepath}. This file is required. Program will exit.")
            sys.exit(1) # Exit if idle.png is missing

        # Load images for each mapped English character
        for english_char, folder_num_str in self.english_to_npl_folder_map.items():
            if folder_num_str == 'idle':
                continue # Already handled idle.png above

            letter_folder_path = os.path.join(self.dataset_image_root_folder, folder_num_str)
            if os.path.isdir(letter_folder_path):
                image_found = False
                for filename in sorted(os.listdir(letter_folder_path)):
                    if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                        filepath = os.path.join(letter_folder_path, filename)
                        img = cv2.imread(filepath, cv2.IMREAD_UNCHANGED)
                        if img is None:
                            print(f"WARNING: Failed to load image {filepath} for char '{english_char}'. Skipping this specific image.")
                            continue # Try next image in folder
                        else:
                            print(f"SUCCESS: Loaded {filename} for '{english_char}'. Shape: {img.shape}, Dtype: {img.dtype}")
                            if img.ndim == 2: # Grayscale
                                self.sign_images[english_char] = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
                            elif img.shape[2] == 4: # RGBA
                                self.sign_images[english_char] = img
                            else: # BGR
                                self.sign_images[english_char] = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                            image_found = True
                            break # Move to the next English letter after finding one valid image
                if not image_found:
                     print(f"ERROR: No valid image found in folder '{letter_folder_path}' for English '{english_char}'. Using blank placeholder.")
                     self.sign_images[english_char] = np.zeros((200, 200, 3), dtype=np.uint8) # Blank fallback
            else:
                print(f"ERROR: Folder '{letter_folder_path}' not found for English '{english_char}'. Using blank placeholder.")
                self.sign_images[english_char] = np.zeros((200, 200, 3), dtype=np.uint8) # Blank fallback

        # Set initial display image to idle
        self.current_sign_image = self.sign_images.get(' ', np.zeros((200, 200, 3), dtype=np.uint8))


    def process_text_for_signs(self, text):
        """
        Processes the recognized text, tokenizes it into individual characters,
        and builds a queue of corresponding NPL alphabet images based on the mapping.
        """
        if not text:
            print("No text received for sign processing.")
            self.stop_sign_display()
            self.current_sign_image = self.sign_images.get(' ', np.zeros((200, 200, 3), dtype=np.uint8))
            return

        processed_text = text.lower() # Convert to lowercase to match keys
        print(f"Processing text for signs: '{processed_text}'")

        # Clear any previous animation sequence and stop existing display thread
        self.stop_sign_display()
        self.animation_queue.clear()

        for char in processed_text:
            if char in self.english_to_npl_folder_map: # Check if we have a mapping for this char
                if char in self.sign_images: # Check if the image was actually loaded
                    self.animation_queue.append(char)
                else:
                    print(f"WARNING: Sign image for character '{char}' was not loaded during initialization. Skipping.")
            elif char.isalpha(): # It's an alphabet character but no specific mapping
                print(f"WARNING: No specific NPL folder mapping or loaded image for English character '{char}'. Skipping.")
            else: # It's a non-alphabetic character (e.g., punctuation, numbers)
                print(f"Skipping non-alphabetic character: '{char}')")

        # After processing, add a space to signal a pause at the end of the word
        if self.animation_queue:
            self.animation_queue.append(' ')


        # Start the new display thread if there are signs to show
        if self.animation_queue:
            self.stop_display_event.clear() # Reset event for new run
            self.display_thread = threading.Thread(target=self._display_signs)
            self.display_thread.daemon = True # Allow main program to exit even if this thread is running
            self.display_thread.start()
        else:
            print("No valid signs to display.")
            self.current_sign_image = self.sign_images.get(' ', np.zeros((200, 200, 3), dtype=np.uint8))

    def _display_signs(self):
        """
        Worker function for the display thread. Iterates through the queue
        and updates the current_sign_image at timed intervals.
        """
        while self.animation_queue and not self.stop_display_event.is_set():
            char_to_display = self.animation_queue.popleft()
            print(f"Displaying sign for: '{char_to_display}'")
            # Update the shared current_sign_image.
            # Use .get() with a default to avoid errors if a char somehow has no image.
            self.current_sign_image = self.sign_images.get(char_to_display, self.sign_images.get(' ', np.zeros((200, 200, 3), dtype=np.uint8)))
            self.last_display_time = time.time() # Update time stamp

            # Wait for the duration of the sign
            time.sleep(self.sign_display_duration)

        # After all signs are played, or if stopped, revert to idle
        if not self.stop_display_event.is_set(): # Only set idle if not explicitly stopped
            print("Finished displaying all signs in sequence.")
            self.current_sign_image = self.sign_images.get(' ', np.zeros((200, 200, 3), dtype=np.uint8))
        self.display_thread = None # Mark thread as finished

    def get_current_sign_image(self):
        """Returns the OpenCV image (NumPy array) of the current sign to display."""
        # This needs to be thread-safe as it's accessed from the main loop
        return self.current_sign_image

    def stop_sign_display(self):
        """Signals the display thread to stop and waits for it to finish."""
        if self.display_thread and self.display_thread.is_alive():
            print("Stopping sign display thread...")
            self.stop_display_event.set() # Set the event to signal stop
            self.display_thread.join(timeout=1.0) # Wait for thread to finish, with timeout
            if self.display_thread.is_alive():
                print("Warning: Sign display thread did not terminate cleanly.")
            self.display_thread = None
            self.animation_queue.clear()
            self.current_sign_image = self.sign_images.get(' ', np.zeros((200, 200, 3), dtype=np.uint8)) # Revert to idle
            self.stop_display_event.clear() # Clear event for next run

if __name__ == "__main__":
    print("imagelogic.py module. This module is intended to be imported.")
    # For testing, you would need to provide a dummy path and inspect its behavior.