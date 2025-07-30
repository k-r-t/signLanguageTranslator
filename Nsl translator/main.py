
import cv2
import threading
import time
import os
import sys
import numpy as np
import platform 

from audio import record_audio_async             
from s2t import speech_to_text                   
import imagelogic
from imagelogic import SignImageLogic 

class NPLSignTranslatorWebcam: 
    def __init__(self):
        self.is_recording = False
        self.recognized_text = "Press 'R' to record speech"
        self.audio_filename = os.path.join("recorded_audio", "recorded_speech.wav")

        self.DATASET_ROOT_PATH = r"C:\Users\Acer Vivobook\Downloads\archive\NSL\Plain Background"
        print(f"Configuring sign images path to: {self.DATASET_ROOT_PATH}")

        # Verify path exists and is not empty
        if not os.path.exists(self.DATASET_ROOT_PATH):
            print(f"Error: Dataset folder not found at: {self.DATASET_ROOT_PATH}")
            print("Please ensure you have unzipped the dataset correctly and the path is accurate.")
            sys.exit(1)
        if not os.listdir(self.DATASET_ROOT_PATH): # Check if the folder is empty
            print(f"Error: Dataset folder is empty at: {self.DATASET_ROOT_PATH}")
            print("Please ensure you have unzipped and copied the contents (0/, 1/, etc.) into it.")
            sys.exit(1)

        self.sign_logic = SignImageLogic(self.DATASET_ROOT_PATH, sign_display_duration=0.6)

        # Create audio recording directory 
        if not os.path.exists("recorded_audio"):
            os.makedirs("recorded_audio")
            print("Created 'recorded_audio' directory.")

        self.text_lock = threading.Lock()

        
        self.run()

    def run(self):
        """Main loop for capturing frames and displaying them."""
        print("\n--- NPL Sign Translator App Ready ---")
        print("Press 'R' to start recording your speech.")
        print("Say a simple Nepali word (e.g., 'namaste').")
        print("The screen will show the recognized text and corresponding NPL signs.")
        print("Press 'Q' to quit.")
        print("-------------------------------------\n")

        while True:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)

            # Get the current sign image from the logic component
            current_sign_img = self.sign_logic.get_current_sign_image() # <--- CORRECT INDENTATION
            if current_sign_img is not None:
               
                target_w = 200 # Desired width for the sign image
                # Calculate target height based on aspect ratio of the original image
                sign_h, sign_w = current_sign_img.shape[0:2]
                target_h = int(target_w * (sign_h / sign_w)) if sign_w > 0 else 200

                resized_sign = cv2.resize(current_sign_img, (target_w, target_h), interpolation=cv2.INTER_AREA)

                frame_h, frame_w, _ = frame.shape
                x_offset = frame_w - target_w - 20 # 20px padding from right
                y_offset = 20 # 20px padding from top

                # Ensure overlay coordinates are within frame bounds
                x_start = max(0, x_offset)
                y_start = max(0, y_offset)
                x_end = min(frame_w, x_offset + target_w)
                y_end = min(frame_h, y_offset + target_h)

                # Slice the resized_sign to fit precisely if it was cut off
                overlay_region_width = x_end - x_start
                overlay_region_height = y_end - y_start

                # Perform alpha blending if the sign image has an alpha channel (for transparency)
                if resized_sign.shape[2] == 4: # If image has an alpha channel (PNGs)
                    alpha_s = resized_sign[:overlay_region_height, :overlay_region_width, 3] / 255.0
                    alpha_l = 1.0 - alpha_s
                    for c in range(0, 3): # Apply alpha blending for RGB channels
                        frame[y_start:y_end, x_start:x_end, c] = \
                            (alpha_s * resized_sign[:overlay_region_height, :overlay_region_width, c] +
                             alpha_l * frame[y_start:y_end, x_start:x_end, c])
                else: # No alpha channel, just copy the RGB/BGR image directly
                    frame[y_start:y_end, x_start:x_end] = resized_sign[:overlay_region_height, :overlay_region_width]


            # Display recognized text on screen
            with self.text_lock: # Ensure thread-safe access to recognized_text
                cv2.putText(frame, self.recognized_text, (50, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2, cv2.LINE_AA) # White text, 2px thick

            cv2.imshow('NPL Sign Translator', frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r') and not self.is_recording:
                self.start_translation_process()

        self.release_resources()

    def start_translation_process(self):
        """Initiates audio recording in a separate thread."""
        self.is_recording = True
        self.update_text_display("Listening...")
        self.sign_logic.stop_sign_display() # Stop any ongoing sign image display

        # Start recording asynchronously. _on_audio_recorded will be called upon completion.
        record_audio_async(self.audio_filename, record_seconds=4, callback=self._on_audio_recorded)

    def _on_audio_recorded(self, filename, error_message):
        """Callback executed after audio recording finishes (runs in audio thread)."""
        if error_message:
            self.update_text_display(f"Recording Error: {error_message}")
            self.is_recording = False
            return

        # Audio recorded, now perform STT and sign logic in *another* thread
        # to ensure this callback returns quickly and doesn't block audio module.
        threading.Thread(target=self._run_stt_and_sign_logic, args=(filename,)).start()

    def _run_stt_and_sign_logic(self, audio_filename):
        """
        Worker function for STT and sign logic. Runs in a separate thread.
        This thread processes the audio and triggers the sign display.
        """
        try:
            recognized_text = speech_to_text(audio_filename)
            if recognized_text:
                self.update_text_display(f"Recognized: {recognized_text}")
                # Pass recognized text to the sign logic for image sequencing
                self.sign_logic.process_text_for_signs(recognized_text)
            else:
                self.update_text_display("Could not understand audio.")
        except Exception as e:
            self.update_text_display(f"STT Error: {e}")
            print(f"STT/Sign Logic Error: {e}")
        finally:
            self.is_recording = False # Reset recording state after all processing is initiated

    def update_text_display(self, text):
        """Updates the text displayed on the OpenCV window (thread-safe)."""
        with self.text_lock:
            self.recognized_text = text

    def release_resources(self):
        self.sign_logic.stop_sign_display() # Ensure sign display thread is cleanly stopped
        cv2.destroyAllWindows()
        print("Resources released. Application exited.")

if __name__ == "__main__":
    app = NPLSignTranslatorWebcam()