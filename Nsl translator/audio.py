# audio.py
import pyaudio
import wave
import os
import threading
import time

# Audio parameters
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

def record_audio_async(output_filename="output.wav", record_seconds=4, callback=None):
    """
    Records audio asynchronously in a separate thread and calls a callback when done.

    Args:
        output_filename (str): The full path and name of the WAV file to save.
        record_seconds (int): The duration in seconds to record.
        callback (callable): A function to call once recording is complete.
                              It will be called with (output_filename, error_message).
    """
    def _record():
        p = pyaudio.PyAudio()
        error_message = None
        stream = None # Initialize stream to None for finally block
        try:
            stream = p.open(format=FORMAT,
                            channels=CHANNELS,
                            rate=RATE,
                            input=True,
                            frames_per_buffer=CHUNK)

            print(f"Recording audio for {record_seconds} seconds...")
            frames = []
            for _ in range(0, int(RATE / CHUNK * record_seconds)):
                data = stream.read(CHUNK, exception_on_overflow=False) # Prevent overflow errors from crashing
                frames.append(data)
            print("Finished recording.")

            output_dir = os.path.dirname(output_filename)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)

            wf = wave.open(output_filename, 'wb')
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(p.get_sample_size(FORMAT))
            wf.setframerate(RATE)
            wf.writeframes(b''.join(frames))
            wf.close()
            print(f"Audio saved to {output_filename}")

        except Exception as e:
            error_message = f"Error during audio recording: {e}"
            print(error_message)
        finally:
            if stream and stream.is_active():
                stream.stop_stream()
                stream.close()
            p.terminate()
            if callback:
                callback(output_filename, error_message)

    # Start recording in a new thread
    thread = threading.Thread(target=_record)
    thread.daemon = True # Allow the main program to exit even if this thread is running
    thread.start()

if __name__ == "__main__":
    def test_callback(filename, error):
        if not error:
            print(f"Callback: Successfully recorded {filename}")
        else:
            print(f"Callback: Error: {error}")

    print("--- Testing audio.py ---")
    test_output_dir = "recorded_audio"
    if not os.path.exists(test_output_dir):
        os.makedirs(test_output_dir)
    test_output_file = os.path.join(test_output_dir, "test_record_webcam.wav")
    try:
        record_audio_async(test_output_file, 3, test_callback)
        print("Recording started in background. Waiting for 4 seconds...")
        time.sleep(4) # Wait for the recording to finish
    except Exception as e:
        print(f"Test setup failed: {e}")