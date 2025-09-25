import sys
import os
import pygame
import random
import mutagen
import json
import hashlib
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QListWidget, QLabel, 
                             QFileDialog, QMessageBox, QFrame, QSlider, QLineEdit,
                             QSpacerItem, QSizePolicy)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor

class LoginWindow(QWidget):
    """
    A window for user login and registration.
    """
    def __init__(self, main_app):
        super().__init__()
        self.main_app = main_app
        self.users_file = "users.json"
        self.init_ui()

    def init_ui(self):
        """
        Initializes the login window UI.
        """
        self.setWindowTitle("Gotify - Login/Register")
        self.setFixedSize(400, 300)
        
        self.setStyleSheet("""
            QWidget {
                background-color: #34495e;
                color: #ecf0f1;
                font-family: Arial;
            }
            QLabel {
                font-size: 16px;
            }
            QLineEdit {
                background-color: #2c3e50;
                border: 1px solid #7f8c8d;
                padding: 10px;
                border-radius: 5px;
                color: #ecf0f1;
            }
            QPushButton {
                background-color: #3498db;
                color: #ecf0f1;
                border: none;
                padding: 12px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title_label = QLabel("Welcome to Gotify")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        layout.addWidget(title_label)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        layout.addWidget(self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.password_input)

        login_button = QPushButton("Login")
        login_button.clicked.connect(self.handle_login)
        layout.addWidget(login_button)

        register_button = QPushButton("Register")
        register_button.clicked.connect(self.handle_register)
        layout.addWidget(register_button)

        self.message_label = QLabel("")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.message_label)

        self.setLayout(layout)

    def load_users(self):
        """
        Loads user data from the JSON file.
        """
        if not os.path.exists(self.users_file):
            return {}
        try:
            with open(self.users_file, 'r') as f:
                return json.load(f)
        except (IOError, json.JSONDecodeError):
            return {}

    def save_users(self, users):
        """
        Saves user data to the JSON file.
        """
        try:
            with open(self.users_file, 'w') as f:
                json.dump(users, f, indent=4)
        except IOError:
            self.message_label.setText("Error saving user data.")

    def handle_login(self):
        """
        Handles the login process by checking credentials.
        """
        username = self.username_input.text()
        password = self.password_input.text()

        if not username or not password:
            self.message_label.setText("Please enter username and password.")
            return

        users = self.load_users()
        hashed_password = hashlib.sha256(password.encode()).hexdigest()

        if username in users and users[username] == hashed_password:
            self.message_label.setText("Login successful!")
            QTimer.singleShot(1000, self.start_main_app)
        else:
            self.message_label.setText("Invalid username or password.")

    def handle_register(self):
        """
        Handles the registration process for a new user.
        """
        username = self.username_input.text()
        password = self.password_input.text()

        if not username or not password:
            self.message_label.setText("Please enter username and password.")
            return

        users = self.load_users()
        if username in users:
            self.message_label.setText("Username already exists. Please choose another.")
            return
        
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        users[username] = hashed_password
        self.save_users(users)
        self.message_label.setText("Registration successful! You can now log in.")

    def start_main_app(self):
        """
        Hides the login window and shows the main music player.
        """
        self.hide()
        self.main_app.show()

class GotifyApp(QMainWindow):
    """
    The main application window for the Gotify music player.
    """
    def __init__(self):
        super().__init__()
        
        # --- Application State and Data ---
        self.music_files = []
        self.current_index = -1
        self.is_playing = False
        self.repeat_mode = False
        self.song_duration = 0
        self.is_fullscreen = False
        
        # --- Pygame Mixer Initialization for Audio Playback ---
        try:
            pygame.mixer.init()
        except pygame.error as e:
            QMessageBox.critical(self, "Error", f"Failed to initialize Pygame mixer: {e}")
            sys.exit(1)

        # --- Timer for Progress Bar and Auto-Advance ---
        self.progress_timer = QTimer(self)
        self.progress_timer.setInterval(1000) # Update every second
        self.progress_timer.timeout.connect(self.update_progress)

        self.init_ui()

    def init_ui(self):
        """
        Initializes the graphical user interface (GUI).
        """
        self.setWindowTitle("Gotify - A Simple Music Player")
        # Removing fixed size to allow full screen and resizing
        self.resize(600, 750) 
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2c3e50;
                color: #ecf0f1;
            }
            QLabel {
                color: #ecf0f1;
            }
            QListWidget {
                background-color: #34495e;
                border: 1px solid #7f8c8d;
                color: #ecf0f1;
                padding: 10px;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #3498db;
                color: #ecf0f1;
                border: none;
                padding: 15px;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton#repeatButton {
                background-color: #2ecc71;
            }
            QPushButton#repeatButton:hover {
                background-color: #27ae60;
            }
            QFrame#controlsFrame {
                background-color: #34495e;
                border-radius: 10px;
                padding: 15px;
            }
            QSlider::groove:horizontal {
                border: 1px solid #999999;
                height: 8px;
                background: #bdc3c7;
                margin: 2px 0;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #3498db;
                border: 1px solid #3498db;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
        """)
        
        # Set up a central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # --- UI Elements ---
        
        # Title Label
        title_label = QLabel("Gotify Music Player")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("Arial", 28, QFont.Weight.Bold))
        main_layout.addWidget(title_label)
        
        # Current Song Label
        self.current_song_label = QLabel("No song loaded")
        self.current_song_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.current_song_label.setFont(QFont("Arial", 16))
        main_layout.addWidget(self.current_song_label)
        
        # Volume Control
        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("Volume"))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        volume_layout.addWidget(self.volume_slider)
        main_layout.addLayout(volume_layout)

        # Progress Bar and Time Labels
        progress_layout = QHBoxLayout()
        self.current_time_label = QLabel("0:00")
        self.current_time_label.setFixedWidth(50)
        self.progress_slider = QSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setRange(0, 0)
        self.total_time_label = QLabel("0:00")
        self.total_time_label.setFixedWidth(50)
        progress_layout.addWidget(self.current_time_label)
        progress_layout.addWidget(self.progress_slider)
        progress_layout.addWidget(self.total_time_label)
        main_layout.addLayout(progress_layout)
        
        # Song List Widget
        self.song_list = QListWidget()
        self.song_list.setFont(QFont("Arial", 12))
        main_layout.addWidget(self.song_list)

        # Playlist Controls Container
        playlist_controls_frame = QFrame()
        playlist_controls_frame.setObjectName("controlsFrame")
        playlist_controls_layout = QHBoxLayout(playlist_controls_frame)
        
        self.add_song_button = QPushButton("➕ Add Song")
        self.clear_playlist_button = QPushButton("🗑️ Clear Playlist")
        self.save_playlist_button = QPushButton("💾 Save Playlist")
        
        playlist_controls_layout.addWidget(self.add_song_button)
        playlist_controls_layout.addWidget(self.clear_playlist_button)
        playlist_controls_layout.addWidget(self.save_playlist_button)
        main_layout.addWidget(playlist_controls_frame)
        
        # Main Controls Container Frame
        controls_frame = QFrame()
        controls_frame.setObjectName("controlsFrame")
        controls_layout = QHBoxLayout(controls_frame)
        controls_layout.setSpacing(10)
        
        # Control Buttons
        self.load_button = QPushButton("📂 Load Folder")
        self.shuffle_button = QPushButton("🔀 Shuffle")
        self.repeat_button = QPushButton("🔁 Repeat Off")
        self.repeat_button.setObjectName("repeatButton")
        self.previous_button = QPushButton("⏮️ Previous")
        self.play_button = QPushButton("▶️ Play")
        self.pause_button = QPushButton("⏸️ Pause")
        self.stop_button = QPushButton("⏹️ Stop")
        self.next_button = QPushButton("⏭️ Next")
        
        controls_layout.addWidget(self.load_button)
        controls_layout.addWidget(self.shuffle_button)
        controls_layout.addWidget(self.repeat_button)
        controls_layout.addWidget(self.previous_button)
        controls_layout.addWidget(self.play_button)
        controls_layout.addWidget(self.pause_button)
        controls_layout.addWidget(self.stop_button)
        controls_layout.addWidget(self.next_button)
        
        main_layout.addWidget(controls_frame)
        
        # Full Screen button
        self.fullscreen_button = QPushButton("Full Screen")
        self.fullscreen_button.clicked.connect(self.toggle_fullscreen)
        main_layout.addWidget(self.fullscreen_button)
        
        # --- Connect Signals and Slots ---
        self.load_button.clicked.connect(self.load_music_folder)
        self.add_song_button.clicked.connect(self.add_song_to_playlist)
        self.clear_playlist_button.clicked.connect(self.clear_playlist)
        self.save_playlist_button.clicked.connect(self.save_playlist)
        self.shuffle_button.clicked.connect(self.shuffle_playlist)
        self.repeat_button.clicked.connect(self.toggle_repeat)
        self.previous_button.clicked.connect(self.previous_song)
        self.play_button.clicked.connect(self.play_song)
        self.pause_button.clicked.connect(self.pause_song)
        self.stop_button.clicked.connect(self.stop_song)
        self.next_button.clicked.connect(self.next_song)
        self.song_list.itemDoubleClicked.connect(self.play_selected_song)
        self.volume_slider.valueChanged.connect(self.set_volume)
        self.progress_slider.sliderMoved.connect(self.seek_position)

    def toggle_fullscreen(self):
        """
        Toggles the window between normal and full-screen mode.
        """
        if self.is_fullscreen:
            self.showNormal()
            self.fullscreen_button.setText("Full Screen")
        else:
            self.showFullScreen()
            self.fullscreen_button.setText("Exit Full Screen")
        self.is_fullscreen = not self.is_fullscreen

    def load_music_folder(self):
        """
        Opens a file dialog to select a music folder and populates the song list.
        """
        directory = QFileDialog.getExistingDirectory(self, "Select Music Folder")
        
        if directory:
            self.music_files = []
            self.song_list.clear()
            
            # Supported file extensions
            supported_formats = (".mp3", ".wav", ".ogg", ".flac")
            
            # Walk through the directory to find music files
            for root, _, files in os.walk(directory):
                for file in files:
                    if file.endswith(supported_formats):
                        full_path = os.path.join(root, file)
                        self.music_files.append(full_path)
                        self.song_list.addItem(os.path.basename(full_path))
            
            if not self.music_files:
                QMessageBox.warning(self, "No Music Found", 
                                    "No supported music files found in the selected folder.")
            else:
                self.current_song_label.setText("Ready to play")

    def add_song_to_playlist(self):
        """
        Adds individual songs to the current playlist.
        """
        supported_formats = "Music Files (*.mp3 *.wav *.ogg *.flac)"
        files, _ = QFileDialog.getOpenFileNames(self, "Select Songs to Add", "", supported_formats)
        
        if files:
            for file_path in files:
                if file_path not in self.music_files:
                    self.music_files.append(file_path)
                    self.song_list.addItem(os.path.basename(file_path))
            self.current_song_label.setText("Songs added to playlist")

    def clear_playlist(self):
        """
        Clears the current playlist and stops playback.
        """
        self.stop_song()
        self.music_files = []
        self.song_list.clear()
        self.current_index = -1
        self.current_song_label.setText("Playlist cleared")

    def save_playlist(self):
        """
        Saves the current music files list to a JSON playlist file.
        """
        if not self.music_files:
            QMessageBox.warning(self, "No Songs to Save", "The current playlist is empty. Please load songs first.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Save Playlist", "", "Playlist Files (*.json)")
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    json.dump(self.music_files, f, indent=4)
                QMessageBox.information(self, "Success", "Playlist saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save playlist: {e}")

    def play_song(self):
        """
        Plays the currently selected song.
        """
        if self.is_playing:
            pygame.mixer.music.unpause()
            self.progress_timer.start()
            return
            
        if self.song_list.currentItem():
            self.current_index = self.song_list.currentRow()
            file_path = self.music_files[self.current_index]
            
            try:
                # Get song duration using mutagen
                audio_info = mutagen.File(file_path)
                self.song_duration = int(audio_info.info.length)
                self.total_time_label.setText(self.format_time(self.song_duration))
                self.progress_slider.setRange(0, self.song_duration)

                pygame.mixer.music.load(file_path)
                pygame.mixer.music.play()
                self.is_playing = True
                self.update_ui_for_playback(file_path)
                self.progress_timer.start()
            except (pygame.error, mutagen.MutagenError) as e:
                QMessageBox.critical(self, "Playback Error", f"Cannot play song or read file metadata: {e}")
                self.is_playing = False
                self.stop_song()
        else:
            QMessageBox.warning(self, "No Song Selected", 
                                "Please select a song from the list or load a folder.")
                                
    def play_selected_song(self, item):
        """
        Plays a song when a list item is double-clicked.
        """
        self.current_index = self.song_list.row(item)
        file_path = self.music_files[self.current_index]
        
        try:
            # Get song duration using mutagen
            audio_info = mutagen.File(file_path)
            self.song_duration = int(audio_info.info.length)
            self.total_time_label.setText(self.format_time(self.song_duration))
            self.progress_slider.setRange(0, self.song_duration)

            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            self.is_playing = True
            self.update_ui_for_playback(file_path)
            self.progress_timer.start()
        except (pygame.error, mutagen.MutagenError) as e:
            QMessageBox.critical(self, "Playback Error", f"Cannot play song or read file metadata: {e}")
            self.is_playing = False
            self.stop_song()

    def pause_song(self):
        """
        Pauses the current song.
        """
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.is_playing = False
            self.progress_timer.stop()
            if self.current_index != -1:
                self.current_song_label.setText("Paused: " + os.path.basename(self.music_files[self.current_index]))
        else:
            QMessageBox.information(self, "Info", "No song is currently playing.")

    def stop_song(self):
        """
        Stops the current song and resets playback state.
        """
        pygame.mixer.music.stop()
        self.is_playing = False
        self.progress_timer.stop()
        self.progress_slider.setValue(0)
        self.current_time_label.setText("0:00")
        self.current_song_label.setText("No song loaded")
        
    def update_ui_for_playback(self, file_path):
        """
        Updates the UI to reflect the current song being played.
        """
        song_name = os.path.basename(file_path)
        self.current_song_label.setText(f"Playing: {song_name}")

    def update_progress(self):
        """
        Updates the progress bar and current time label.
        Automatically advances to the next song if one finishes.
        """
        if pygame.mixer.music.get_busy():
            current_pos_ms = pygame.mixer.music.get_pos()
            current_pos_s = current_pos_ms // 1000
            
            self.progress_slider.setValue(current_pos_s)
            self.current_time_label.setText(self.format_time(current_pos_s))

            if current_pos_s >= self.song_duration - 1: # -1 to account for rounding errors
                self.next_song()
        else:
            self.stop_song()
        
    def set_volume(self, value):
        """
        Sets the music playback volume.
        """
        pygame.mixer.music.set_volume(value / 100.0)

    def seek_position(self, value):
        """
        Seeks to the selected position in the song.
        """
        if self.is_playing and self.song_duration > 0:
            # pygame.mixer.music.set_pos(seconds) is not reliable for mp3 files.
            # The best way to seek is to stop and restart from the new position.
            pygame.mixer.music.stop()
            # Play from the new position in seconds.
            pygame.mixer.music.play(start=value)
            self.is_playing = True
            self.progress_timer.start()

    def format_time(self, seconds):
        """
        Converts seconds to a formatted minute:second string.
        """
        minutes = seconds // 60
        seconds = seconds % 60
        return f"{minutes}:{seconds:02d}"

    def toggle_repeat(self):
        """
        Toggles repeat mode and updates the button text.
        """
        self.repeat_mode = not self.repeat_mode
        if self.repeat_mode:
            self.repeat_button.setText("🔁 Repeat On")
            self.repeat_button.setStyleSheet("background-color: #27ae60;")
        else:
            self.repeat_button.setText("🔁 Repeat Off")
            self.repeat_button.setStyleSheet("background-color: #3498db;")

    def shuffle_playlist(self):
        """
        Shuffles the current playlist.
        """
        if not self.music_files:
            QMessageBox.information(self, "Info", "No songs loaded to shuffle.")
            return
            
        self.stop_song()
        random.shuffle(self.music_files)
        
        # Re-populate the list widget with the shuffled songs
        self.song_list.clear()
        for file_path in self.music_files:
            self.song_list.addItem(os.path.basename(file_path))
            
        self.current_index = -1
        QMessageBox.information(self, "Shuffle", "Playlist has been shuffled. Click Play or double-click a song to begin.")
        
    def next_song(self):
        """
        Skips to the next song in the playlist, or repeats if repeat mode is on.
        """
        if not self.music_files:
            QMessageBox.information(self, "Info", "No songs loaded to play next.")
            return
        
        if self.repeat_mode:
            self.play_song()
            return

        # Stop current song
        self.stop_song()
        
        # Calculate the index of the next song, wrapping around
        self.current_index = (self.current_index + 1) % len(self.music_files)

        # Select the next song in the list widget and play it
        self.song_list.setCurrentRow(self.current_index)
        self.play_song()
        
    def previous_song(self):
        """
        Goes back to the previous song in the playlist.
        """
        if not self.music_files:
            QMessageBox.information(self, "Info", "No songs loaded to play previous.")
            return

        # Stop current song
        self.stop_song()
        
        # Calculate the index of the previous song, wrapping around
        self.current_index = (self.current_index - 1 + len(self.music_files)) % len(self.music_files)
        
        # Select the previous song in the list widget and play it
        self.song_list.setCurrentRow(self.current_index)
        self.play_song()

def main():
    """
    Main function to run the application.
    """
    app = QApplication(sys.argv)
    
    # Create the main music player app instance
    gotify_app = GotifyApp()
    
    # Create and show the login window first
    login_window = LoginWindow(gotify_app)
    login_window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
