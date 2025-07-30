
import speech_recognition as sr
import os

def speech_to_text(audio_filename):
    """
    Transcribes audio from a WAV file to text using Google Web Speech API.

    Args:
        audio_filename (str): The full path to the WAV audio file.

    Returns:
        str: The recognized text, or an empty string if recognition fails.
    """
    r = sr.Recognizer()
    try:
        if not os.path.exists(audio_filename):
            raise FileNotFoundError(f"Audio file not found: {audio_filename}")

        with sr.AudioFile(audio_filename) as source:
            print(f"Transcribing audio from {audio_filename} using Google Speech Recognition...")
            audio_data = r.record(source)

            text = r.recognize_google(audio_data)
            print(f"Recognized text: '{text}'")
            return text
    except sr.UnknownValueError:
        print("Speech Recognition could not understand audio (UnknownValueError).")
        return ""
    except sr.RequestError as e:
        print(f"Could not request results from Google Speech Recognition service; "
              f"check internet connection or API limits: {e} (RequestError).")
        return ""
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return ""
    except Exception as e:
        print(f"An unexpected error occurred during speech recognition: {e}")
        return ""

if __name__ == "__main__":
    print("--- Testing s2t.py ---") # Changed for consistency
    test_audio_file = os.path.join("recorded_audio", "test_record_webcam.wav")
    if os.path.exists(test_audio_file):
        recognized_text = speech_to_text(test_audio_file)
        print(f"Test STT result: '{recognized_text}'")
    else:
        print(f"Skipping test: '{test_audio_file}' not found. "
              "Please run 'audio.py' first to create a test audio file.") # Changed for consistency