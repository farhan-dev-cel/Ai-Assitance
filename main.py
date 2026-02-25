import pyttsx3
import speech_recognition as sr
import webbrowser
import os
import subprocess
import datetime
import pywhatkit
import time
import sys
import gui

# ---------- Configuration & Constants ----------
SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://www.github.com",
    "facebook": "https://www.facebook.com",
    "typing": "https://www.typingclub.com",
    "chess": "https://www.chess.com/",
    "movie": "https://www.movie.gov/", # Note: This URL looks potentially incorrect or placeholder-like
    "chat": "https://chat.openai.com/",
    "notes": "https://www.codewithharry.com"
}

APPS = {
    "camera": "microsoft.windows.camera:",
    "code": r"I:\App&Soft\Microsoft VS Code\_\Code.exe",
    "pycharm": r"I:\software setup\pycharm\PyCharm 2025.2.1.1\bin\pycharm64.exe",
    "notepad": "notepad.exe",
    "games": r"C:\Program Files\Ray\Application\ray.exe",
    "task" : r"C:\Users\Hp\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Chrome Apps\Google Tasks.lnk",
    "cursor": r"I:\cursor\Cursor.exe"
}

CONTACTS = {
    "farhan": "+923046282711",
    "father": "+923007675257"
}

TODO_FILE = "todolist.txt"

class FarhanAssistant:
    def __init__(self, ui_callback=None):
        self.ui_callback = ui_callback
        self.engine = pyttsx3.init()
        # Optimize voice settings if needed
        try:
            voices = self.engine.getProperty('voices')
            # Jarvis-like Voice Selection (Prefer Male/David)
            found_voice = False
            for voice in voices:
                if "david" in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    found_voice = True
                    break
            
            if not found_voice:
                for voice in voices:
                    if "english" in voice.name.lower():
                        self.engine.setProperty('voice', voice.id)
                        break
            
            self.engine.setProperty('rate', 150)  # Slower, more composed speed
        except Exception:
            pass # Use defaults if error
        
        self.recognizer = sr.Recognizer()
        self.is_listening = True

    def update_ui(self, status, text=""):
        """Call the UI callback function if it exists."""
        if self.ui_callback:
            try:
                self.ui_callback(status, text)
            except Exception:
                pass

    def say(self, text):
        """Speak the given text."""
        print(f"🤖 Farhan: {text}")
        self.update_ui("speaking", text)
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"Error speaking: {e}")
        self.update_ui("idle", "")

    def listen(self):
        """Listen for audio input and return the recognized text."""
        with sr.Microphone() as source:
            print("\n🎙️ Listening...")
            self.update_ui("listening", "Listening...")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            try:
                # Increased timeout/phrase_time_limit for better UX
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=8)
            except sr.WaitTimeoutError:
                self.update_ui("idle", "")
                return ""
            except Exception:
                self.update_ui("idle", "")
                return ""

        try:
            print("mn🔍 Recognizing...")
            self.update_ui("processing", "Recognizing...")
            query = self.recognizer.recognize_google(audio, language='en-in')
            print(f"👤 You said: {query}")
            return query.lower()
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            self.say("Network error. Please check your connection.")
            return ""
        except Exception as e:
            print(f"Error: {e}")
            return ""

    # ---------- Feature Methods ----------

    def open_website(self, command):
        for site, url in SITES.items():
            if site in command:
                self.say(f"Opening {site.capitalize()}...")
                webbrowser.open(url)
                return True
        return False

    def open_app(self, command):
        for app_name, path in APPS.items():
            if app_name in command:
                self.say(f"Opening {app_name.capitalize()}...")
                try:
                    if path.endswith(":"): # Windows Store App
                        subprocess.run(f"start {path}", shell=True)
                    elif os.path.exists(path) or path.endswith(".exe"):
                        # Use Popen to not block
                        subprocess.Popen([path], shell=True)
                    else:
                        subprocess.run(f"start {path}", shell=True) # Try generic start
                except Exception as e:
                    self.say(f"Could not open {app_name}. Error: {e}")
                return True
        return False

    def send_whatsapp(self):
        self.say("Who do you want to message?")
        name = self.listen()
        if not name:
             self.say("I didn't hear a name.")
             return True

        # Fuzzy matching or direct check
        contact_number = None
        for contact, number in CONTACTS.items():
            if contact in name:
                contact_number = number
                break
        
        if contact_number:
            self.say(f"What should I send to {name}?")
            message = self.listen()
            if message:
                self.say(f"Sending message to {name}...")
                try:
                    # wait_time=15 (default) might be long, but safe. 
                    # tab_close=True helps clean up.
                    pywhatkit.sendwhatmsg_instantly(contact_number, message, tab_close=True)
                    self.say("Message sent.")
                except Exception as e:
                    self.say("Failed to send message.")
                    print(e)
            else:
                self.say("I didn't hear a message.")
        else:
            self.say(f"Contact {name} not found.")
        return True

    def manage_todo(self, command):
        if "add task" in command:
            task = command.replace("add task", "").strip()
            if not task:
                self.say("What task should I add?")
                task = self.listen()
            
            if task and task != "":
                with open(TODO_FILE, "a") as f:
                    f.write(task + "\n")
                self.say(f"Added task: {task}")
            return True

        elif "show tasks" in command or "to do list" in command:
            if not os.path.exists(TODO_FILE):
                self.say("List is empty.")
                return True
            
            with open(TODO_FILE, "r") as f:
                tasks = [line.strip() for line in f.readlines() if line.strip()]
            
            if tasks:
                self.say("Here are your tasks:")
                for i, t in enumerate(tasks, 1):
                    print(f"{i}. {t}")
                    self.say(t)
            else:
                self.say("List is empty.")
            return True

        elif "remove task" in command or "delete task" in command:
            if not os.path.exists(TODO_FILE):
                self.say("List is empty.")
                return True

            task_to_remove = command.replace("remove task", "").replace("delete task", "").strip()
            if not task_to_remove:
                self.say("Which task to remove?")
                task_to_remove = self.listen()

            with open(TODO_FILE, "r") as f:
                lines = f.readlines()
            
            new_lines = []
            removed = False
            for line in lines:
                if task_to_remove.lower() in line.lower() and not removed:
                    removed = True
                    continue
                new_lines.append(line)
            
            with open(TODO_FILE, "w") as f:
                f.writelines(new_lines)
            
            if removed:
                self.say(f"Removed task: {task_to_remove}")
            else:
                self.say("Task not found.")
            return True
        
        return False

    def tell_time(self):
        now = datetime.datetime.now()
        current_time = now.strftime("%I:%M %p")
        self.say(f"The time is {current_time}.")
        return True

    def wikipedia_search(self, command):
        # Trigger on "who is", "what is", "wikipedia"
        search_query = command.replace("wikipedia", "").replace("who is", "").replace("what is", "").strip()
        if not search_query:
            return False
            
        self.say(f"Searching Wikipedia for {search_query}...")
        try:
            # pywhatkit.info prints output.
            pywhatkit.info(search_query, lines=2)
            return True
        except Exception:
            self.say("I couldn't find anything on Wikipedia.")
            return False

    def run(self):
        self.say("Hello, I am Farhan, your AI assistant. How can I help you?")
        
        while self.is_listening:
            command = self.listen()
            if not command:
                continue

            # Standard Logic
            if any(word in command for word in ["stop", "exit", "quit", "bye"]):
                self.say("Goodbye!")
                break
            
            # Wake word logic 
            if "farhan" in command:
                self.say("Yes, I am here!")
                continue

            # Execution Priority
            if self.open_website(command):
                continue
            
            if self.open_app(command):
                continue

            if "message" in command and "whatsapp" in command: 
               self.send_whatsapp()
               continue
            elif "message" in command and ("send" in command or "whatsapp" in command): 
               self.send_whatsapp()
               continue

            if any(x in command for x in ["task", "list", "to do"]):
                if self.manage_todo(command):
                    continue

            if "time" in command:
                self.tell_time()
                continue
            
            if "wikipedia" in command or "who is" in command or "what is" in command:
                self.wikipedia_search(command)
                continue

            # Default: Search Google or echo
            if "search" in command:
                query = command.replace("search", "").strip()
                self.say(f"Searching Google for {query}")
                pywhatkit.search(query)
            elif "play" in command:
                 song = command.replace("play", "").strip()
                 self.say(f"Playing {song}")
                 pywhatkit.playonyt(song)
            else:
                pass 

if __name__ == "__main__":
    app = FarhanAssistant()
    try:
        app.run()
    except KeyboardInterrupt:
        print("\nExiting...")
