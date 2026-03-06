import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
import speech_recognition as sr
from googletrans import Translator
import pyttsx3
import threading
import langdetect
import sounddevice as sd
import soundfile as sf
import numpy as np
import io
import warnings
import sys
warnings.filterwarnings('ignore')

class TamilEnglishVoiceAssistant(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Tamil-English AI Voice Translator Assistant")
        self.geometry("700x600")
        self.frames = {}
        self.voice = "male"  # default voice
        self.listening = False
        self.recognizer = sr.Recognizer()
        self.translator = Translator()
        self.engine = pyttsx3.init()
        # Set up voices
        voices = self.engine.getProperty('voices')
        self.male_voice = voices[0].id if voices else None
        self.female_voice = voices[1].id if len(voices) > 1 else None
        # Background animation colors (natural shades)
        self.colors = ["#e8f5e8", "#f1f8e9", "#e0f2f1", "#e0f7fa", "#f3e5f5"]  # light greens, blues, purples
        self.color_index = 0
        self.animate_background()
        self.show_login()

    def animate_background(self):
        """Animate the background with natural colors."""
        self.config(bg=self.colors[self.color_index])
        self.color_index = (self.color_index + 1) % len(self.colors)
        self.after(2000, self.animate_background)  # Change every 2 seconds

    def show_login(self):
        """Display the login page."""
        frame = tk.Frame(self, bg=self.cget('bg'))
        self.frames["login"] = frame
        ttk.Label(frame, text="Welcome to AI Voice Assistant", font=("Arial", 16, "bold")).pack(pady=20)
        ttk.Label(frame, text="Username:", font=("Arial", 12)).pack(pady=5)
        self.username_entry = ttk.Entry(frame, font=("Arial", 12))
        self.username_entry.pack(pady=5)
        ttk.Label(frame, text="Password:", font=("Arial", 12)).pack(pady=5)
        self.password_entry = ttk.Entry(frame, show="*", font=("Arial", 12))
        self.password_entry.pack(pady=5)
        ttk.Button(frame, text="Login", command=self.login).pack(pady=20)
        frame.pack(expand=True, fill=tk.BOTH)

    def login(self):
        """Handle login validation."""
        username = self.username_entry.get()
        password = self.password_entry.get()
        if username == "admin" and password == "password":
            self.frames["login"].pack_forget()
            self.show_settings()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password")

    def show_settings(self):
        """Display the settings page for voice selection."""
        frame = tk.Frame(self, bg=self.cget('bg'))
        self.frames["settings"] = frame
        ttk.Label(frame, text="Select Assistant Voice:", font=("Arial", 16, "bold")).pack(pady=20)
        self.voice_var = tk.StringVar(value=self.voice)
        ttk.Radiobutton(frame, text="Male Voice", variable=self.voice_var, value="male", style="TRadiobutton").pack(pady=10)
        ttk.Radiobutton(frame, text="Female Voice", variable=self.voice_var, value="female", style="TRadiobutton").pack(pady=10)
        ttk.Button(frame, text="Save Settings", command=self.save_settings).pack(pady=20)
        frame.pack(expand=True, fill=tk.BOTH)

    def save_settings(self):
        """Save the selected voice and proceed to main page."""
        self.voice = self.voice_var.get()
        self.frames["settings"].pack_forget()
        self.show_main()

    def show_main(self):
        """Display the main assistant page."""
        frame = tk.Frame(self, bg=self.cget('bg'))
        self.frames["main"] = frame
        self.mic_button = ttk.Button(frame, text="Enable Microphone", command=self.toggle_mic, style="Accent.TButton")
        self.mic_button.pack(pady=15)
        self.status_label = ttk.Label(frame, text="Status: Not Listening", font=("Arial", 12))
        self.status_label.pack(pady=10)
        ttk.Label(frame, text="Spoken Text:", font=("Arial", 12, "bold")).pack(pady=5)
        self.spoken_text_area = scrolledtext.ScrolledText(frame, height=8, wrap=tk.WORD, font=("Arial", 10))
        self.spoken_text_area.pack(pady=5, fill=tk.BOTH, expand=True, padx=10)
        ttk.Label(frame, text="Translated Text:", font=("Arial", 12, "bold")).pack(pady=5)
        self.translated_text_area = scrolledtext.ScrolledText(frame, height=8, wrap=tk.WORD, font=("Arial", 10))
        self.translated_text_area.pack(pady=5, fill=tk.BOTH, expand=True, padx=10)
        frame.pack(expand=True, fill=tk.BOTH)

    def toggle_mic(self):
        """Toggle microphone listening state."""
        if self.listening:
            self.listening = False
            self.mic_button.config(text="Enable Microphone")
            self.status_label.config(text="Status: Not Listening")
        else:
            self.listening = True
            self.mic_button.config(text="Disable Microphone")
            self.status_label.config(text="Status: Listening")
            threading.Thread(target=self.listen_and_process).start()

    def listen_and_process(self):
        """Continuously listen for speech and process it using sounddevice."""
        try:
            CHUNK = 2048
            RATE = 16000
            
            self.status_label.config(text="Status: Listening (recording started)")
            self.spoken_text_area.insert(tk.END, "[SYSTEM]: Recording audio...\n")
            self.spoken_text_area.see(tk.END)
            
            while self.listening:
                try:
                    # Record audio using sounddevice
                    duration = 5  # seconds
                    audio_data = sd.rec(int(RATE * duration), samplerate=RATE, channels=1, dtype=np.float32)
                    sd.wait()
                    
                    # Convert to bytes for speech recognition
                    audio_bytes = (audio_data * 32767).astype(np.int16).tobytes()
                    audio = sr.AudioData(audio_bytes, RATE, 2)
                    
                    # Try to recognize in English first
                    try:
                        text = self.recognizer.recognize_google(audio, language='en-US')
                        detected_lang = 'en'
                    except sr.UnknownValueError:
                        # If not English, try Tamil
                        try:
                            text = self.recognizer.recognize_google(audio, language='ta-IN')
                            detected_lang = 'ta'
                        except sr.UnknownValueError:
                            self.spoken_text_area.insert(tk.END, "[SYSTEM]: No speech detected, retrying...\n")
                            self.spoken_text_area.see(tk.END)
                            continue  # No speech detected
                    
                    # Display spoken text
                    self.spoken_text_area.insert(tk.END, f"[{detected_lang.upper()}]: {text}\n")
                    self.spoken_text_area.see(tk.END)
                    
                    # Translate
                    if detected_lang == 'ta':
                        translated = self.translator.translate(text, src='ta', dest='en').text
                        self.translated_text_area.insert(tk.END, f"[EN]: {translated}\n")
                        self.translated_text_area.see(tk.END)
                        self.speak(translated, 'en')
                    elif detected_lang == 'en':
                        translated = self.translator.translate(text, src='en', dest='ta').text
                        self.translated_text_area.insert(tk.END, f"[TA]: {translated}\n")
                        self.translated_text_area.see(tk.END)
                        self.speak(translated, 'ta')
                except sr.WaitTimeoutError:
                    continue
                except sr.RequestError as e:
                    self.spoken_text_area.insert(tk.END, f"[ERROR]: API error - {e}\n")
                    self.spoken_text_area.see(tk.END)
                    continue
                except Exception as e:
                    self.spoken_text_area.insert(tk.END, f"[ERROR]: {str(e)}\n")
                    self.spoken_text_area.see(tk.END)
                    continue
        except Exception as e:
            self.status_label.config(text=f"Status: Error - {str(e)}")
            messagebox.showerror("Audio Error", f"Error accessing audio: {str(e)}\n\nMake sure your microphone is connected and properly configured.")

    def speak(self, text, lang):
        """Convert text to speech using selected voice."""
        if self.voice == "male" and self.male_voice:
            self.engine.setProperty('voice', self.male_voice)
        elif self.voice == "female" and self.female_voice:
            self.engine.setProperty('voice', self.female_voice)
        self.engine.say(text)
        self.engine.runAndWait()

if __name__ == "__main__":
    app = TamilEnglishVoiceAssistant()
    try:
        app.mainloop()
    except KeyboardInterrupt:
        sys.exit(0)
