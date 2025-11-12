import speech_recognition as sr
import pyttsx3
import datetime
import webbrowser
import os
import json
import requests
import smtplib
import threading
import re
import math
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional, Tuple
from pathlib import Path


try:
    import wikipedia
except ImportError:
    print("Warning: 'wikipedia' module not found. Run 'pip install wikipedia'")
try:
    import pyjokes
except ImportError:
    print("Warning: 'pyjokes' module not found. Run 'pip install pyjokes'")


WHAT_IS = 'what is'
WHO_IS = 'who is'
TURN_ON = 'turn on'
TURN_OFF = 'turn off'
LIVING_ROOM = 'living room'
BEDROOM = 'bedroom'
TELL_ME_ABOUT = 'tell me about'

GREETING_KEYWORDS = ['hello', 'hi', 'hey', 'good morning', 'good evening', 'good afternoon']
TIME_KEYWORDS = ['time', 'what time is it', 'current time']
DATE_KEYWORDS = ['date', 'what is the date', 'today', "what's the date"]
SEARCH_KEYWORDS = ['search', 'google', 'look up', 'find information about']
WIKIPEDIA_KEYWORDS = ['wikipedia', WHO_IS, WHAT_IS, TELL_ME_ABOUT]
WEATHER_KEYWORDS = ['weather', 'temperature', 'forecast']
EMAIL_KEYWORDS = ['send email', 'email', 'send mail', 'compose email']
REMINDER_KEYWORDS = ['remind me', 'set reminder', 'reminder']
JOKE_KEYWORDS = ['joke', 'make me laugh', 'tell me a joke', 'funny']
NEWS_KEYWORDS = ['news', 'headlines', 'latest news']
SMART_HOME_KEYWORDS = [TURN_ON, TURN_OFF, 'dim', 'brighten', 'set temperature']
MUSIC_KEYWORDS = ['play music', 'play song', 'music', 'play', 'pause music', 'stop music', 'next song', 'previous song']
OPEN_APP_KEYWORDS = ['open', 'launch', 'start application']
CALCULATE_KEYWORDS = ['calculate', WHAT_IS, 'solve', 'compute', 'evaluate']
CUSTOM_KEYWORDS = ['custom', 'my command']
EXIT_KEYWORDS = ['exit', 'quit', 'bye', 'goodbye', 'stop']

EMAIL_PATTERN = r'to\s+(\S+@\S+)'
MESSAGE_PATTERN = r'message\s+(.+)'
REMINDER_TO_PATTERN = r'remind me to\s+(.+)(?=\s+in|\s+at|$)'
TIME_PATTERNS = [r'in (\d+) (minute|hour|day)', r'at (\d+):(\d+)', r'at (\d+) (am|pm)']


class Config:
    OPENWEATHER_API_KEY = "edfa0013aa40e992303ec255bf4f9939"
    NEWS_API_KEY = "pub_8160497108134253b52232c9bcf7b4a0"
    EMAIL_ADDRESS = "omkarmourya8369@gmail.com"
    EMAIL_PASSWORD = "Nikki@0203"
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587

    SMART_HOME_API_URL = "your_smart_home_api_url"
    SMART_HOME_TOKEN = "your_smart_home_token"

    VOICE_RATE = 175
    VOICE_VOLUME = 0.9

    MUSIC_LIBRARY_PATH = "C:\\Users\\Lenovo user\\Music"
    SUPPORTED_AUDIO_FORMATS = ['.mp3', '.wav', '.flac', '.m4a', '.ogg']

    PREFERENCES_FILE = "user_preferences.json"
    CUSTOM_COMMANDS_FILE = "custom_commands.json"
    REMINDERS_FILE = "reminders.json"


class VoiceEngine:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', Config.VOICE_RATE)
        self.engine.setProperty('volume', Config.VOICE_VOLUME)
        self._set_default_voice()

    def _set_default_voice(self) -> None:
        voices = self.engine.getProperty('voices')
        if len(voices) > 1:
            self.engine.setProperty('voice', voices[1].id)

    def speak(self, text: str) -> None:
        print(f"🤖 Assistant: {text}")
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except RuntimeError as e:
            print(f"❌ Speech Error: {e}")

    def change_voice(self, voice_index: int = 0) -> None:
        voices = self.engine.getProperty('voices')
        if 0 <= voice_index < len(voices):
            self.engine.setProperty('voice', voices[voice_index].id)


class SpeechRecognizer:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8

    def listen(self, timeout: int = 5, phrase_time_limit: int = 10) -> Optional[str]:
        try:
            with sr.Microphone() as source:
                print("🎤 Listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)

            print("🔄 Processing...")
            query = self.recognizer.recognize_google(audio, language='en-IN')
            print(f"👤 You: {query}")
            return query.lower()

        except sr.WaitTimeoutError:
            print("⏰ No speech detected")
            return None
        except sr.UnknownValueError:
            print("❓ Could not understand audio")
            return None
        except sr.RequestError as e:
            print(f"❌ Recognition Error: Google Speech API Error: {e}")
            return None
        except OSError as e:
            print(f"❌ Microphone Error: {e}. Check if PyAudio is correctly installed or device is in use.")
            return None


class MusicPlayer:
    def __init__(self, voice_engine: VoiceEngine):
        self.voice = voice_engine
        self.playlist: List[str] = []
        self.current_index: int = 0
        self.is_playing: bool = False
        self.music_library_path = Path(Config.MUSIC_LIBRARY_PATH)
        self._scan_music_library()

    def _scan_music_library(self) -> None:
        try:
            if self.music_library_path.exists():
                for ext in Config.SUPPORTED_AUDIO_FORMATS:
                    self.playlist.extend(self.music_library_path.rglob(f'*{ext}'))
                self.playlist = [str(p) for p in self.playlist]
                random.shuffle(self.playlist)
                print(f"🎵 Found {len(self.playlist)} songs in library")
            else:
                print(f"⚠️ Music library path not found: {self.music_library_path}")
        except Exception as e:
            print(f"❌ Error scanning music library: {e}")

    def play_song(self, song_name: Optional[str] = None) -> str:
        if not self.playlist:
            return "No music files found in your library. Please add songs to your Music folder and check the Config."

        try:
            song_path = None
            if song_name:
                matching_songs = [s for s in self.playlist if song_name.lower() in Path(s).stem.lower()]
                if matching_songs:
                    song_path = matching_songs[0]
                    self.current_index = self.playlist.index(song_path)
                else:
                    return f"Song '{song_name}' not found in library"
            else:
                if not (0 <= self.current_index < len(self.playlist)):
                    self.current_index = 0
                song_path = self.playlist[self.current_index]

            self._play_file(song_path)
            song_title = Path(song_path).stem
            self.is_playing = True
            return f"Now playing: {song_title}"

        except Exception as e:
            return f"Error playing music: {str(e)}"

    def _play_file(self, file_path: str) -> None:
        try:
            if os.name == 'nt':
                os.startfile(file_path)
            elif os.name == 'posix':
                if 'darwin' in os.sys.platform:
                    os.system(f'open "{file_path}"')
                else:
                    os.system(f'xdg-open "{file_path}"')
        except Exception as e:
            print(f"Error opening music file: {e}")

    def pause_music(self) -> str:
        self.is_playing = False
        return "Music paused. Note: You may need to manually stop/pause the current song in your media player."

    def next_song(self) -> str:
        if not self.playlist:
            return "No songs in playlist"
        self.current_index = (self.current_index + 1) % len(self.playlist)
        return self.play_song()

    def previous_song(self) -> str:
        if not self.playlist:
            return "No songs in playlist"
        self.current_index = (self.current_index - 1) % len(self.playlist)
        return self.play_song()

    def play_on_youtube(self, song_name: str) -> str:
        try:
            search_query = song_name.replace(' ', '+')
            youtube_url = f"https://www.youtube.com/results?search_query={search_query}"
            webbrowser.open(youtube_url)
            return f"Opening YouTube search for: {song_name}"
        except Exception as e:
            return f"Error opening YouTube: {str(e)}"


class AdvancedCalculator:
    def __init__(self):
        self.safe_functions = {
            'sin': math.sin,
            'cos': math.cos,
            'tan': math.tan,
            'sqrt': math.sqrt,
            'log': math.log,
            'log10': math.log10,
            'exp': math.exp,
            'pow': pow,
            'abs': abs,
            'round': round,
            'floor': math.floor,
            'ceil': math.ceil,
            'pi': math.pi,
            'e': math.e
        }
        self.allowed_symbols = set('0123456789+-*/(). ')

    def evaluate(self, expression: str) -> str:
        try:
            cleaned = self._clean_expression(expression)
            cleaned = self._convert_voice_to_math(cleaned)

            if not self._is_safe_expression(cleaned):
                return "Invalid or unsafe mathematical expression detected."

            result = self._safe_eval(cleaned)
            return f"The answer is {result}"

        except ZeroDivisionError:
            return "Error: Division by zero is not allowed."
        except ValueError as e:
            return f"Math error: {str(e)}"
        except Exception as e:
            return f"Unable to calculate: {str(e)}"

    def _clean_expression(self, expression: str) -> str:
        keywords = ['calculate', 'what is', 'solve', 'compute', 'evaluate']
        expr = expression.lower()
        for keyword in keywords:
            expr = expr.replace(keyword, '')
        return expr.strip()

    def _convert_voice_to_math(self, expression: str) -> str:
        result = self._apply_voice_conversions(expression)
        result = self._balance_parentheses(result)
        return result

    def _apply_voice_conversions(self, expression: str) -> str:
        conversions = {
            'plus': '+',
            'minus': '-',
            'times': '*',
            'multiplied by': '*',
            'divided by': '/',
            'to the power of': '**',
            'power': '**',
            'squared': '**2',
            'cubed': '**3',
            'square root of': 'sqrt(',
            'sine': 'sin(',
            'cosine': 'cos(',
            'tangent': 'tan(',
            'log': 'log(',
            'natural log': 'log(',
            'percent': '/100',
            'percentage': '/100'
        }

        result = expression
        for voice, symbol in conversions.items():
            result = result.replace(voice, symbol)

        return result

    def _balance_parentheses(self, expression: str) -> str:
        open_count = expression.count('(')
        close_count = expression.count(')')

        if open_count > close_count:
            return expression + ')' * (open_count - close_count)

        return expression

    def _is_safe_expression(self, expression: str) -> bool:
        test_expr = expression

        for func in self.safe_functions.keys():
            test_expr = test_expr.replace(func, '')

        return all(c in self.allowed_symbols for c in test_expr)

    def _safe_eval(self, expression: str):
        safe_dict = {"__builtins__": None}
        safe_dict.update(self.safe_functions)

        try:
            result = eval(expression, safe_dict)
            return round(result, 6) if isinstance(result, float) else result
        except Exception as e:
            raise ValueError(f"Evaluation error: {str(e)}")


class NLPProcessor:
    def __init__(self):
        self.intent_patterns = {
            'greeting': GREETING_KEYWORDS,
            'time': TIME_KEYWORDS,
            'date': DATE_KEYWORDS,
            'search': SEARCH_KEYWORDS,
            'wikipedia': WIKIPEDIA_KEYWORDS,
            'weather': WEATHER_KEYWORDS,
            'email': EMAIL_KEYWORDS,
            'reminder': REMINDER_KEYWORDS,
            'joke': JOKE_KEYWORDS,
            'news': NEWS_KEYWORDS,
            'smart_home': SMART_HOME_KEYWORDS,
            'music': MUSIC_KEYWORDS,
            'open_app': OPEN_APP_KEYWORDS,
            'calculate': CALCULATE_KEYWORDS,
            'custom_command': CUSTOM_KEYWORDS,
            'exit': EXIT_KEYWORDS
        }

    def extract_intent(self, query: str) -> str:
        query = query.lower().strip()

        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if pattern in query:
                    return intent

        return 'unknown'

    def extract_entities(self, query: str, intent: str) -> Dict:
        entities = {}

        if intent == 'weather':
            entities = self._extract_weather_entities(query)
        elif intent == 'email':
            entities = self._extract_email_entities(query)
        elif intent == 'reminder':
            entities = self._extract_reminder_entities(query)
        elif intent in ('search', 'wikipedia'):
            entities = self._extract_search_entities(query)
        elif intent == 'music':
            entities = self._extract_music_entities(query)

        return entities

    def _extract_music_entities(self, query: str) -> Dict:
        entities = {}
        keywords = ['play music', 'play song', 'music', 'play', 'pause music', 'stop music', 'next song', 'previous song']

        for keyword in keywords:
            if keyword in query:
                parts = query.split(keyword, 1)
                if len(parts) > 1:
                    entities['song_name'] = parts[1].strip()
                    break

        return entities

    def _extract_weather_entities(self, query: str) -> Dict:
        entities = {}
        match = re.search(r'in\s+([\w\s]+)$', query)
        if match:
             entities['city'] = match.group(1).strip()
        return entities

    def _extract_email_entities(self, query: str) -> Dict:
        entities = {}

        email_match = re.search(EMAIL_PATTERN, query)
        if email_match:
            entities['recipient'] = email_match.group(1)

        message_match = re.search(MESSAGE_PATTERN, query)
        if message_match:
            entities['message'] = message_match.group(1)

        return entities

    def _extract_reminder_entities(self, query: str) -> Dict:
        entities = {}

        for pattern in TIME_PATTERNS:
            match = re.search(pattern, query)
            if match:
                entities['time'] = match.group(0)
                break

        to_match = re.search(REMINDER_TO_PATTERN, query)
        if to_match:
            entities['reminder_text'] = to_match.group(1).strip()

        return entities

    def _extract_search_entities(self, query: str) -> Dict:
        entities = {}
        keywords = ['search for', 'google', 'look up', 'about', WHO_IS, WHAT_IS, TELL_ME_ABOUT, 'wikipedia']

        keywords.sort(key=len, reverse=True)

        for keyword in keywords:
            if keyword in query:
                parts = query.split(keyword, 1)
                if len(parts) > 1:
                    entities['search_term'] = parts[1].strip()
                    break

        if not entities.get('search_term'):
            words = query.split()
            if WHAT_IS in query and len(words) > 2:
                entities['search_term'] = ' '.join(words[words.index('is') + 1:])


        return entities


class TaskAutomation:
    def __init__(self, voice_engine: VoiceEngine):
        self.voice = voice_engine

    def get_time(self) -> str:
        now = datetime.datetime.now()
        return now.strftime("%I:%M %p")

    def get_date(self) -> str:
        now = datetime.datetime.now()
        return now.strftime("%A, %B %d, %Y")

    def get_weather(self, city: str = "Mumbai") -> str:
        try:
            api_key = Config.OPENWEATHER_API_KEY
            if api_key == "YOUR_OPENWEATHER_API_KEY":
                 return "Weather API key is not configured. Please update Config.OPENWEATHER_API_KEY."

            base_url = "https://api.openweathermap.org/data/2.5/weather"

            params = {
                'q': city,
                'appid': api_key,
                'units': 'metric'
            }

            response = requests.get(base_url, params=params, timeout=5)
            data = response.json()

            if data.get('cod') == 200:
                return self._format_weather_response(data, city)
            elif data.get('cod') == '404':
                return f"City {city} not found."
            else:
                 return f"Unable to fetch weather: {data.get('message', 'Unknown Error')}"


        except requests.RequestException as e:
            return f"Unable to fetch weather due to network error: {str(e)}"

    def _format_weather_response(self, data: Dict, city: str) -> str:
        main = data['main']
        weather = data['weather'][0]

        temp = main['temp']
        humidity = main['humidity']
        description = weather['description']

        return (f"Weather in {city}: Temperature is {temp}°C, "
                f"humidity is {humidity}%, and conditions are {description}")

    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        try:
            if Config.EMAIL_ADDRESS == "your_email@gmail.com":
                 print("Email configuration is a placeholder. Skipping actual send.")
                 return False

            msg = self._create_email_message(recipient, subject, body)
            self._send_via_smtp(msg, recipient)
            return True

        except smtplib.SMTPAuthenticationError:
            print("Email Error: Authentication failed. Check EMAIL_ADDRESS and EMAIL_PASSWORD (use an App Password).")
            return False
        except smtplib.SMTPException as e:
            print(f"Email Error: {e}")
            return False

    def _create_email_message(self, recipient: str, subject: str, body: str) -> MIMEMultipart:
        msg = MIMEMultipart()
        msg['From'] = Config.EMAIL_ADDRESS
        msg['To'] = recipient
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        return msg

    def _send_via_smtp(self, msg: MIMEMultipart, recipient: str) -> None:
        server = smtplib.SMTP(Config.SMTP_SERVER, Config.SMTP_PORT)
        server.starttls()
        server.login(Config.EMAIL_ADDRESS, Config.EMAIL_PASSWORD)

        text = msg.as_string()
        server.sendmail(Config.EMAIL_ADDRESS, recipient, text)
        server.quit()

    def set_reminder(self, reminder_text: str, delay_seconds: int) -> None:

        def reminder_task():
            import time
            time.sleep(delay_seconds)
            self.voice.speak(f"Reminder: {reminder_text}")

        thread = threading.Thread(target=reminder_task)
        thread.daemon = True
        thread.start()

        self._save_reminder(reminder_text, delay_seconds)

    def _save_reminder(self, text: str, delay: int) -> None:
        try:
            reminders = self._load_existing_reminders()
            reminder = {
                'text': text,
                'timestamp': datetime.datetime.now().isoformat(),
                'delay': delay
            }
            reminders.append(reminder)

            with open(Config.REMINDERS_FILE, 'w', encoding='utf-8') as f:
                json.dump(reminders, f, indent=4)

        except (IOError, json.JSONDecodeError) as e:
            print(f"Reminder save error: {e}")

    def _load_existing_reminders(self) -> List:
        if os.path.exists(Config.REMINDERS_FILE):
            try:
                with open(Config.REMINDERS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def get_news(self, category: str = 'general') -> str:
        try:
            api_key = Config.NEWS_API_KEY
            if api_key == "YOUR_NEWS_API_KEY":
                 return "News API key is not configured. Please update Config.NEWS_API_KEY."

            url = f"https://newsdata.io/api/1/news?apikey={api_key}&country=in&category={category}"

            response = requests.get(url, timeout=5)
            data = response.json()

            if data.get('status') == 'success':
                return self._format_news_headlines(data.get('results', []))

            return "Unable to fetch news"

        except requests.RequestException as e:
            return f"News fetch error: {str(e)}"

    def _format_news_headlines(self, articles: List) -> str:
        if not articles:
            return "No news available at the moment"

        headlines = "Here are the top headlines: "

        for i, article in enumerate(articles[:5], 1):
            title = article.get('title', article.get('description', f'Headline number {i}'))
            title = title.replace('\n', ' ').strip()
            headlines += f"{i}. {title}. "

        return headlines

    def wikipedia_search(self, query: str) -> str:
        if 'wikipedia' not in globals():
             return "Wikipedia module not installed. Run: pip install wikipedia"

        try:
            result = wikipedia.summary(query, sentences=2)
            return result
        except wikipedia.exceptions.DisambiguationError as e:
            return f"Multiple results found. Please be more specific: {', '.join(e.options[:3])}"
        except wikipedia.exceptions.PageError:
            return "No Wikipedia page found for that query"
        except Exception as e:
            return f"Wikipedia search error: {str(e)}"

    def tell_joke(self) -> str:
        if 'pyjokes' not in globals():
            return "Pyjokes module not installed. Run: pip install pyjokes"

        try:
            return pyjokes.get_joke()
        except Exception:
            return "Why did the programmer quit? Because they didn't get arrays!"

    def web_search(self, query: str) -> None:
        url = f"https://www.google.com/search?q={query}"
        webbrowser.open(url)

    def open_application(self, app_name: str) -> bool:
        apps = {
            'notepad': 'notepad.exe',
            'calculator': 'calc.exe',
            'chrome': 'chrome.exe',
            'edge': 'msedge.exe',
            'vscode': 'code',
            'terminal': 'cmd' if os.name == 'nt' else 'gnome-terminal'
        }

        try:
            command = apps.get(app_name)
            if command:
                if os.name == 'nt':
                    os.startfile(command)
                else:
                    os.system(f"{command} &")
                return True
            return False
        except OSError:
            return False


class SmartHomeController:
    def __init__(self):
        self.devices = {
            'lights': [LIVING_ROOM, BEDROOM, 'kitchen'],
            'thermostat': ['home'],
            'fans': [BEDROOM, LIVING_ROOM]
        }
        self.api_config_message = "Note: This is a placeholder. Configure your Smart Home API in Config for real control."

    def control_device(self, action: str, device: str, location: str = 'home') -> str:

        if action in [TURN_ON, 'on']:
            response = f"Simulating: Turning on {device} in {location}"
        elif action in [TURN_OFF, 'off']:
            response = f"Simulating: Turning off {device} in {location}"
        elif 'dim' in action or 'brighten' in action:
            response = f"Simulating: Adjusting {device} brightness in {location}"
        else:
            response = f"Simulating: Executing {action} on {device}"

        return f"{response}. {self.api_config_message}"


class CustomizationManager:
    def __init__(self):
        self.preferences = self._load_preferences()
        self.custom_commands = self._load_custom_commands()

    def _get_default_preferences(self) -> Dict:
        return {
            'name': 'User',
            'default_city': 'Mumbai',
            'preferred_news_category': 'technology',
            'voice_type': 1
        }

    def _load_preferences(self) -> Dict:
        try:
            if os.path.exists(Config.PREFERENCES_FILE):
                with open(Config.PREFERENCES_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except (IOError, json.JSONDecodeError):
            pass

        return self._get_default_preferences()

    def _load_custom_commands(self) -> Dict:
        try:
            if os.path.exists(Config.CUSTOM_COMMANDS_FILE):
                with open(Config.CUSTOM_COMMANDS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except (IOError, json.JSONDecodeError):
            pass

        return {}

    def save_preference(self, key: str, value: any) -> None:
        self.preferences[key] = value
        try:
            with open(Config.PREFERENCES_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.preferences, f, indent=4)
        except IOError as e:
            print(f"Error saving preferences: {e}")

    def add_custom_command(self, trigger: str, action: str) -> None:
        self.custom_commands[trigger] = action
        try:
            with open(Config.CUSTOM_COMMANDS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.custom_commands, f, indent=4)
        except IOError as e:
            print(f"Error saving custom commands: {e}")

    def get_preference(self, key: str, default=None):
        return self.preferences.get(key, default)


class CommandHandler:
    def __init__(self, voice_engine: VoiceEngine, task_automation: TaskAutomation,
                 smart_home: SmartHomeController, customization: CustomizationManager,
                 speech_recognizer: SpeechRecognizer, music_player: MusicPlayer,
                 calculator: AdvancedCalculator):
        self.voice = voice_engine
        self.tasks = task_automation
        self.smart_home = smart_home
        self.customization = customization
        self.recognizer = speech_recognizer
        self.music_player = music_player
        self.calculator = calculator

    def handle_greeting(self) -> None:
        responses = [
            "Hello! How can I assist you?",
            "Hi there! What can I do for you?",
            "Hey! Ready to help!"
        ]
        self.voice.speak(random.choice(responses))

    def handle_time(self) -> None:
        time = self.tasks.get_time()
        self.voice.speak(f"The current time is {time}")

    def handle_date(self) -> None:
        date = self.tasks.get_date()
        self.voice.speak(f"Today is {date}")

    def handle_weather(self, entities: Dict) -> None:
        city = entities.get('city') or self.customization.get_preference('default_city', 'Mumbai')

        self.voice.speak(f"Fetching weather for {city}")
        weather_info = self.tasks.get_weather(city)
        self.voice.speak(weather_info)

    def handle_email(self, entities: Dict) -> None:
        recipient, message = self._get_email_details(entities)

        if recipient and message:
            self._send_email_with_feedback(recipient, message)
        else:
            self.voice.speak("Email cancelled due to missing recipient or message.")

    def _get_email_details(self, entities: Dict) -> Tuple[Optional[str], Optional[str]]:
        recipient = entities.get('recipient')
        message = entities.get('message')

        if not recipient:
            self.voice.speak("Please tell me the recipient email address")
            recipient_query = self.recognizer.listen()
            if recipient_query:
                recipient = recipient_query.replace(' dot ', '.').replace(' at ', '@').replace(' space ', '').strip()

        if not message:
            self.voice.speak("What should be the message?")
            message_query = self.recognizer.listen()
            if message_query:
                message = message_query

        return recipient, message

    def _send_email_with_feedback(self, recipient: str, message: str) -> None:
        self.voice.speak("Attempting to send email")
        success = self.tasks.send_email(recipient, "Voice Assistant Email", message)

        if success:
            self.voice.speak("Email sent successfully")
        else:
            self.voice.speak("Failed to send email. Check your configuration or API details.")

    def handle_reminder(self, entities: Dict) -> None:
        reminder_text = entities.get('reminder_text')
        time_str = entities.get('time')

        if not reminder_text:
            reminder_text = self._get_reminder_text()

        if not time_str:
            self.voice.speak("When should I remind you? For example, in 5 minutes.")
            time_query = self.recognizer.listen()
            if time_query:
                time_str = time_query

        if reminder_text and time_str:
            delay = self._parse_time_delay(time_str)
            if delay > 0:
                self.tasks.set_reminder(reminder_text, delay)
                self.voice.speak(f"Reminder set for '{reminder_text}' in {time_str}")
                return

        self.voice.speak("Reminder cancelled, I couldn't determine the time or the text.")

    def _get_reminder_text(self) -> Optional[str]:
        self.voice.speak("What should I remind you about?")
        reminder_query = self.recognizer.listen()
        return reminder_query

    def _parse_time_delay(self, time_str: str) -> int:
        time_str = time_str.lower()
        match_min_hour = re.search(r'in (\d+) (minute|hour|day)s?', time_str)

        if match_min_hour:
            value = int(match_min_hour.group(1))
            unit = match_min_hour.group(2)
            if 'minute' in unit:
                return value * 60
            if 'hour' in unit:
                return value * 3600
            if 'day' in unit:
                return value * 86400

        return 300

    def handle_news(self) -> None:
        category = self.customization.get_preference('preferred_news_category', 'general')
        self.voice.speak(f"Fetching latest news in the {category} category")
        news = self.tasks.get_news(category)
        self.voice.speak(news)

    def handle_joke(self) -> None:
        joke = self.tasks.tell_joke()
        self.voice.speak(joke)

    def handle_wikipedia(self, entities: Dict) -> None:
        search_term = self._get_search_term(entities, "What would you like to know about on Wikipedia?")

        if search_term:
            self.voice.speak(f"Searching Wikipedia for {search_term}")
            result = self.tasks.wikipedia_search(search_term)
            self.voice.speak(result)

    def handle_search(self, entities: Dict) -> None:
        search_term = self._get_search_term(entities, "What would you like me to search for?")

        if search_term:
            self.voice.speak(f"Searching for {search_term}")
            self.tasks.web_search(search_term)

    def _get_search_term(self, entities: Dict, prompt: str) -> Optional[str]:
        search_term = entities.get('search_term')

        if not search_term:
            self.voice.speak(prompt)
            search_query = self.recognizer.listen()
            if search_query:
                search_term = search_query

        return search_term

    def handle_music(self, entities: Dict) -> None:
        action = entities.get('action', 'play')
        song_name = entities.get('song_name')

        if action == 'play':
            result = self.music_player.play_song(song_name)
            self.voice.speak(result)

            if 'not found' in result.lower() and song_name:
                self.voice.speak("Since I couldn't find it locally, would you like me to search YouTube?")
                response = self.recognizer.listen(timeout=3, phrase_time_limit=3)
                if response and 'yes' in response:
                    youtube_result = self.music_player.play_on_youtube(song_name)
                    self.voice.speak(youtube_result)

        elif action == 'pause':
            result = self.music_player.pause_music()
            self.voice.speak(result)

        elif action == 'next':
            result = self.music_player.next_song()
            self.voice.speak(result)

        elif action == 'previous':
            result = self.music_player.previous_song()
            self.voice.speak(result)

    def handle_smart_home(self) -> None:
        result = self.smart_home.control_device(TURN_ON, 'lights', LIVING_ROOM)
        self.voice.speak(result)

    def handle_open_app(self, query: str) -> None:
        apps = ['notepad', 'calculator', 'chrome', 'edge', 'vscode', 'terminal']

        for app in apps:
            if app in query:
                self._open_application_with_feedback(app)
                return

        self.voice.speak("Application not recognized or is not in my list of supported apps")

    def _open_application_with_feedback(self, app: str) -> None:
        success = self.tasks.open_application(app)
        if success:
            self.voice.speak(f"Opening {app}")
        else:
            self.voice.speak(f"Unable to open {app}. It might not be installed or configured in my system path.")

    def handle_calculate(self, query: str) -> None:
        result = self.calculator.evaluate(query)
        self.voice.speak(result)

    def handle_unknown(self) -> None:
        responses = [
            "I'm not sure how to help with that. Could you please rephrase?",
            "I didn't quite understand. Can you try again?",
            "Sorry, I don't know how to do that yet. Try 'calculate 2 plus 2' or 'play music'."
        ]
        self.voice.speak(random.choice(responses))


class AdvancedVoiceAssistant:
    def __init__(self):
        print("🚀 Initializing Advanced Voice Assistant...")

        self.voice_engine = VoiceEngine()
        self.speech_recognizer = SpeechRecognizer()

        self.customization = CustomizationManager()
        self.nlp_processor = NLPProcessor()

        self.task_automation = TaskAutomation(self.voice_engine)
        self.smart_home = SmartHomeController()
        self.music_player = MusicPlayer(self.voice_engine)
        self.calculator = AdvancedCalculator()

        self.command_handler = CommandHandler(
            self.voice_engine, self.task_automation, self.smart_home,
            self.customization, self.speech_recognizer, self.music_player,
            self.calculator
        )

        self.is_running = False
        print("✅ Voice Assistant Ready!\n")

    def greet_user(self) -> None:
        hour = datetime.datetime.now().hour

        if 0 <= hour < 12:
            greeting = "Good Morning"
        elif 12 <= hour < 18:
            greeting = "Good Afternoon"
        else:
            greeting = "Good Evening"

        name = self.customization.get_preference('name', 'User')
        self.voice_engine.speak(f"{greeting} {name}! I am your advanced voice assistant with music and math capabilities. How can I help you today?")

    def process_command(self, query: str) -> None:
        if not query:
            return

        intent = self.nlp_processor.extract_intent(query)
        entities = self.nlp_processor.extract_entities(query, intent)

        print(f"📍 Intent: {intent}")
        if entities:
            print(f"📦 Entities: {entities}")

        self._execute_command(intent, entities, query)

    def _execute_command(self, intent: str, entities: Dict, query: str) -> None:
        try:
            command_map = {
                'greeting': lambda: self.command_handler.handle_greeting(),
                'time': lambda: self.command_handler.handle_time(),
                'date': lambda: self.command_handler.handle_date(),
                'weather': lambda: self.command_handler.handle_weather(entities),
                'email': lambda: self.command_handler.handle_email(entities),
                'reminder': lambda: self.command_handler.handle_reminder(entities),
                'news': lambda: self.command_handler.handle_news(),
                'joke': lambda: self.command_handler.handle_joke(),
                'wikipedia': lambda: self.command_handler.handle_wikipedia(entities),
                'search': lambda: self.command_handler.handle_search(entities),
                'smart_home': lambda: self.command_handler.handle_smart_home(),
                'music': lambda: self.command_handler.handle_music(entities),
                'open_app': lambda: self.command_handler.handle_open_app(query),
                'calculate': lambda: self.command_handler.handle_calculate(query),
                'exit': lambda: self.handle_exit(),
                'unknown': lambda: self.command_handler.handle_unknown()
            }

            handler = command_map.get(intent, command_map['unknown'])
            handler()

        except Exception as e:
            print(f"❌ Command processing error: {e}")
            self.voice_engine.speak("Sorry, I encountered an error processing that command")

    def handle_exit(self) -> None:
        self.voice_engine.speak("Goodbye! Have a great day!")
        self.is_running = False

    def run(self) -> None:
        self.is_running = True
        self.greet_user()

        while self.is_running:
            try:
                print("\n" + "="*50)
                query = self.speech_recognizer.listen()

                if query:
                    self.process_command(query)

            except KeyboardInterrupt:
                print("\n\n⚠️ Interrupted by user")
                self.handle_exit()
                break
            except Exception as e:
                print(f"❌ Unhandled Error in main loop: {e}")
                continue


def main():
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║  🤖 ADVANCED VOICE ASSISTANT                              ║
    ║                                                           ║
    ║                                                           ║
    ║  ✅ Speech Recognition & NLP  🎵 MUSIC PLAYER             ║
    ║  ✅ Time, Date, Weather     🔢 ADVANCED MATH CALCULATOR ║
    ║  ✅ Email Automation        ✅ Jokes & Entertainment      ║
    ║  ✅ Reminders & Notifications  ✅ Custom Commands         ║
    ║  ✅ News Updates            ✅ Smart Home Control         ║
    ║  ✅ Wikipedia Search        ✅ Application Launcher       ║
    ║  ✅ Web Search                                            ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    print("--- 📚 Usage Examples ---")
    print("🎵 Music:")
    print("   - 'Play song bohemian rhapsody'")
    print("   - 'Next song'")
    print("🔢 Math:")
    print("   - 'Calculate 25 plus 17'")
    print("   - 'What is square root of 144'")
    print("📧 Email/Reminders:")
    print("   - 'Send email to test@example.com message this is a test'")
    print("   - 'Remind me to call the doctor in 15 minutes'")
    print("--- 🛠️ Dependencies ---")
    print("-------------------------")

    try:
        assistant = AdvancedVoiceAssistant()
        assistant.run()
    except Exception as e:
        print(f"\n❌ Fatal Error during startup: {e}")


if __name__ == "__main__":
    main()
