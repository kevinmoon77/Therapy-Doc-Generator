# main.py - Full Therapy Doc Generator with Cohere API Key Loading, Validation, and Toggle Buttons UI

import sys
import os
import json
import hashlib
import threading
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QTextEdit, QListWidget, QComboBox, QMessageBox,
    QSplitter, QScrollArea, QGridLayout, QFrame, QInputDialog
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
import cohere

# Load config and API key
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')

def load_api_key():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r') as f:
            config = json.load(f)
            return config.get("COHERE_API_KEY")
    return None

COHERE_API_KEY = load_api_key()

# Debug print to confirm key loading
print(f"Cohere API key loaded: {COHERE_API_KEY[:4]}...{COHERE_API_KEY[-4:]}")

if not COHERE_API_KEY:
    raise ValueError("Cohere API key not found in config.json.")

cohere_client = cohere.Client(COHERE_API_KEY)

def validate_api_key(client):
    try:
        client.list_models()
        return True
    except Exception:
        return False

if not validate_api_key(cohere_client):
    raise ValueError("Invalid Cohere API key. Please check your config.json.")

# ------------------ User and Cache Setup ------------------

USER_DB = {'user': '123123'}
USER_DATA_FILE = 'user_data.json'
CACHE_DIR = 'cache_notes'

SUBSPECIALTIES = {
    'Physical Therapy': [
        'Neurological PT', 'Orthopedic PT', 'Geriatric PT', 'TherEx', 'TherAct'
    ],
    'Occupational Therapy': [
        'Cognitive Rehab OT', 'Hand Therapy', 'TherEx', 'TherAct'
    ],
    'Speech Therapy': [
        'Cognitive Communication', 'Language Disorders', 'Dysphagia', 'Voice/Fluency'
    ]
}

BUTTON_LABELS = {
    'TherEx': {
        'Symptoms': [
            "Muscle Weakness", "Fatigue", "Joint Pain"
        ],
        'Observations': [
            "Lower extremity strengthening", "Balance training", "Endurance exercises"
        ],
        'Responses': [
            "Improved ROM", "Increased stability", "Tolerated activity well"
        ]
    },
    'TherAct': {
        'Symptoms': [
            "Limited ADL independence", "Decreased coordination"
        ],
        'Observations': [
            "Dressing training", "Fine motor coordination", "Adaptive technique training"
        ],
        'Responses': [
            "Better task completion", "Enhanced dexterity", "Engaged in therapy"
        ]
    },
    'Cognitive Communication': {
        'Symptoms': [
            "Memory lapses", "Attention difficulties"
        ],
        'Observations': [
            "Memory strategies training", "Problem-solving tasks"
        ],
        'Responses': [
            "Improved recall", "Focused attention"
        ]
    },
    'Dysphagia': {
        'Symptoms': [
            "Difficulty swallowing", "Aspiration risk"
        ],
        'Observations': [
            "Swallowing safety strategies", "Diet modification"
        ],
        'Responses': [
            "Safe oral intake maintained", "Reduced coughing"
        ]
    },
    'Voice/Fluency': {
        'Symptoms': [
            "Voice strain", "Stuttering"
        ],
        'Observations': [
            "Resonant voice exercises", "Fluency shaping"
        ],
        'Responses': [
            "Improved vocal quality", "Reduced speech blocks"
        ]
    },
}

PROMPT_TEMPLATES = {
    'TherEx': (
        "Document a Therapeutic Exercise session with clinical observations: {observations}. "
        "Patient symptoms: {symptoms}. "
        "Therapist responses: {responses}. "
        "Justify skilled therapy for maintaining/improving safety and function. Document per Medicare rules."
    ),
    'TherAct': (
        "Document a Therapeutic Activity session with clinical observations: {observations}. "
        "Patient symptoms: {symptoms}. "
        "Therapist responses: {responses}. "
        "Justify skilled therapy for improving ADL independence as per Medicare requirements."
    ),
    'Cognitive Communication': (
        "Document Cognitive Communication therapy with clinical observations: {observations}. "
        "Patient symptoms: {symptoms}. "
        "Therapist responses: {responses}. "
        "Support skilled service justification according to Medicare guidelines."
    ),
    'Dysphagia': (
        "Document a Dysphagia therapy session with clinical observations: {observations}. "
        "Patient symptoms: {symptoms}. "
        "Therapist responses: {responses}. "
        "Justify skilled swallowing therapy as required by Medicare."
    ),
    'Voice/Fluency': (
        "Document a Voice and Fluency therapy session covering observations: {observations}, symptoms: {symptoms}, responses: {responses}. "
        "Include skilled service justification."
    )
}

def load_user_data():
    if os.path.exists(USER_DATA_FILE):
        with open(USER_DATA_FILE, 'r') as f:
            return json.load(f)
    return {'templates': {}, 'feedback': []}

def save_user_data(data):
    with open(USER_DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def cache_key(discipline, subspecialty, symptoms, observations, responses, extra_text):
    key_str = (discipline + '|' + subspecialty + '|' +
               '|'.join(sorted(symptoms)) + '|' +
               '|'.join(sorted(observations)) + '|' +
               '|'.join(sorted(responses)) + '|' +
               extra_text)
    return hashlib.sha256(key_str.encode('utf-8')).hexdigest()

def save_note_to_cache(key, note_text):
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)
    path = os.path.join(CACHE_DIR, f"{key}.json")
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'note': note_text}, f)

def load_note_from_cache(key):
    path = os.path.join(CACHE_DIR, f"{key}.json")
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('note')
    return None

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Therapy Doc Generator Login")
        self.resize(350, 180)
        self.layout = QVBoxLayout()
        self.setStyleSheet("background-color: #f0f0f5;")
        label_font = QFont("Segoe UI", 10)

        self.label_user = QLabel("Username:")
        self.label_user.setFont(label_font)
        self.input_user = QLineEdit()
        self.label_pass = QLabel("Password:")
        self.label_pass.setFont(label_font)
        self.input_pass = QLineEdit()
        self.input_pass.setEchoMode(QLineEdit.Password)
        self.login_button = QPushButton("Login")
        self.login_button.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.login_button.setStyleSheet("background-color:#4CAF50; color:white; padding:8px;")
        self.change_pass_button = QPushButton("Change Password")
        self.change_pass_button.setFont(QFont("Segoe UI", 9))
        self.change_pass_button.setStyleSheet("color:#3333cc; background: transparent; border:none;")
        self.layout.addWidget(self.label_user)
        self.layout.addWidget(self.input_user)
        self.layout.addWidget(self.label_pass)
        self.layout.addWidget(self.input_pass)
        self.layout.addWidget(self.login_button)
        self.layout.addWidget(self.change_pass_button)
        self.setLayout(self.layout)
        self.login_button.clicked.connect(self.login)
        self.change_pass_button.clicked.connect(self.change_password)

    def login(self):
        user = self.input_user.text()
        pw = self.input_pass.text()
        if user in USER_DB and USER_DB[user] == pw:
            self.close()
            self.main_window = MainWindow(user)
            self.main_window.show()
        else:
            QMessageBox.warning(self, "Login Failed", "Incorrect username or password.")

    def change_password(self):
        user = self.input_user.text()
        pw = self.input_pass.text()
        if user in USER_DB and USER_DB[user] == pw:
            new_pw, ok = QInputDialog.getText(self, "Change Password", "Enter new password:", QLineEdit.Password)
            if ok and new_pw:
                USER_DB[user] = new_pw
                QMessageBox.information(self, "Password Changed", "Password updated successfully.")
        else:
            QMessageBox.warning(self, "Error", "Please enter valid username and current password to change password.")

class MainWindow(QMainWindow):
    def __init__(self, username):
        super().__init__()
        self.username = username
        self.setWindowTitle(f"Therapy Doc Generator - Logged in as {username}")
        self.resize(1400, 950)
        self.user_data = load_user_data()
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QWidget {font-family: 'Segoe UI'; font-size: 11pt; color: #222; background:#fafcff;}
            QPushButton {background-color: #007ACC; color: white; border-radius: 8px; padding: 14px 20px; font-size:14pt;}
            QPushButton:hover {background-color: #005f9e;}
            QPushButton:checked {background-color: #004080; font-weight: bold; color: white;}
            QTextEdit, QLineEdit {background: white; border: 1px solid #ccc; border-radius: 6px; padding: 8px; font-size: 12pt;}
            QListWidget {background: white; border: 1px solid #bbb; border-radius: 6px;}
            QLabel {font-weight: 600; font-size: 12pt;}
            QScrollArea {border: none;}
        """)

        splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(splitter)

        # Left Panel: Select disciplines and subspecialties
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        label_discipline = QLabel("Select Disciplines:")
        left_layout.addWidget(label_discipline)

        self.disc_combo = QComboBox()
        self.disc_combo.addItems(list(SUBSPECIALTIES.keys()))
        left_layout.addWidget(self.disc_combo)

        label_subspec = QLabel("Select Subspecialties (Ctrl+Click multiple):")
        left_layout.addWidget(label_subspec)

        self.subspec_list = QListWidget()
        self.subspec_list.setSelectionMode(QListWidget.MultiSelection)
        left_layout.addWidget(self.subspec_list)

        self.obs_scroll = QScrollArea()
        self.obs_scroll.setWidgetResizable(True)
        self.obs_container = QWidget()
        self.obs_layout = QVBoxLayout(self.obs_container)
        self.obs_scroll.setWidget(self.obs_container)
        left_layout.addWidget(self.obs_scroll)

        self.clear_selection_btn = QPushButton("Clear All Selections")
        left_layout.addWidget(self.clear_selection_btn)

        left_layout.addStretch()
        splitter.addWidget(left_panel)

        # Center Panel: Generated note and inputs
        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)

        label_generated = QLabel("Generated Clinical Notes (Copy-Paste):")
        center_layout.addWidget(label_generated)

        self.generated_notes_box = QTextEdit()
        self.generated_notes_box.setReadOnly(True)
        center_layout.addWidget(self.generated_notes_box)

        controls_layout = QHBoxLayout()
        self.extra_input = QLineEdit()
        self.extra_input.setPlaceholderText("Enter extra note details (applies to all)...")
        controls_layout.addWidget(self.extra_input, 5)

        self.gen_notes_btn = QPushButton("Generate Clinical Notes")
        controls_layout.addWidget(self.gen_notes_btn, 2)

        self.tumble_btn = QPushButton("Tumble All")
        controls_layout.addWidget(self.tumble_btn, 2)

        center_layout.addLayout(controls_layout)
        splitter.addWidget(center_panel)

        # Right Panel: Compliance & feedback
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        label_compliance = QLabel("Compliance Suggestions:")
        right_layout.addWidget(label_compliance)

        self.suggestions_box = QTextEdit()
        self.suggestions_box.setReadOnly(True)
        right_layout.addWidget(self.suggestions_box)

        feedback_label = QLabel("App Feedback:")
        right_layout.addWidget(feedback_label)

        feedback_buttons_layout = QHBoxLayout()
        self.thumbs_up_btn = QPushButton("👍")
        self.thumbs_down_btn = QPushButton("👎")
        feedback_buttons_layout.addWidget(self.thumbs_up_btn)
        feedback_buttons_layout.addWidget(self.thumbs_down_btn)
        right_layout.addLayout(feedback_buttons_layout)

        right_layout.addStretch()
        splitter.addWidget(right_panel)

        # Populate subspecialties for selected discipline
        self.populate_subspecs(self.disc_combo.currentText())

        # Connections
        self.disc_combo.currentIndexChanged.connect(lambda: self.populate_subspecs(self.disc_combo.currentText()))
        self.subspec_list.itemSelectionChanged.connect(self.populate_obs_buttons)
        self.clear_selection_btn.clicked.connect(self.clear_all_selections)
        self.gen_notes_btn.clicked.connect(self.handle_generate_notes)
        self.tumble_btn.clicked.connect(self.handle_tumble_notes)

    def populate_subspecs(self, discipline):
        self.subspec_list.clear()
        for subspec in SUBSPECIALTIES.get(discipline, []):
            self.subspec_list.addItem(subspec)
        self.populate_obs_buttons()

    def clear_all_selections(self):
        self.subspec_list.clearSelection()
        self.populate_obs_buttons()

    def populate_obs_buttons(self):
        # Clear previous buttons/widgets
        for i in reversed(range(self.obs_layout.count())):
            widget = self.obs_layout.takeAt(i).widget()
            if widget:
                widget.deleteLater()
        self.obs_buttons = {}

        selected_subspecs = [item.text() for item in self.subspec_list.selectedItems()]
        for subspec in selected_subspecs:
            sub_label = QLabel(f"{subspec} Observations / Symptoms / Responses:")
            sub_label.setStyleSheet("font-weight: bold; margin-top: 10px; margin-bottom: 6px;")
            self.obs_layout.addWidget(sub_label)

            # Prepare grid layout for buttons
            container = QWidget()
            grid = QGridLayout(container)

            buttons_list = []

            subspec_data = BUTTON_LABELS.get(subspec, {})
            for category in ['Symptoms', 'Observations', 'Responses']:
                labels = subspec_data.get(category, [])
                if labels:
                    header_label = QLabel(category + ":")
                    header_label.setStyleSheet("font-style: italic; margin-top: 8px; margin-bottom: 4px;")
                    self.obs_layout.addWidget(header_label)
                    for idx, text in enumerate(labels):
                        row = idx // 4
                        col = idx % 4
                        btn = QPushButton(text)
                        btn.setCheckable(True)
                        btn.setMinimumHeight(40)
                        btn.setMinimumWidth(180)
                        btn.setStyleSheet("""
                            QPushButton {
                                font-size: 13pt;
                                background-color: #d2e3fc;
                                border-radius: 8px;
                                margin: 4px;
                            }
                            QPushButton:checked {
                                background-color: #005f9e;
                                color: white;
                                font-weight: bold;
                            }
                            QPushButton:hover {
                                background-color: #a2caff;
                            }
                        """)
                        grid.addWidget(btn, row, col)
                        buttons_list.append(btn)

            self.obs_buttons[subspec] = buttons_list
            self.obs_layout.addWidget(container)

    def gather_selected_buttons(self, subspec):
        buttons = self.obs_buttons.get(subspec, [])
        return [btn.text() for btn in buttons if btn.isChecked()]

    def handle_generate_notes(self):
        discipline = self.disc_combo.currentText()
        selected_subspecs = [item.text() for item in self.subspec_list.selectedItems()]
        extra_note = self.extra_input.text().strip()

        combined_notes = []
        compliance_notes = []

        threads = []
        result_dict = {}

        def generate_note_for(subspec):
            symptoms = []
            observations = []
            responses = []

            selected_texts = self.gather_selected_buttons(subspec)
            category_map = BUTTON_LABELS.get(subspec, {})

            for cat in ['Symptoms', 'Observations', 'Responses']:
                cat_labels = category_map.get(cat, [])
                if cat == 'Symptoms':
                    symptoms.extend([t for t in selected_texts if t in cat_labels])
                elif cat == 'Observations':
                    observations.extend([t for t in selected_texts if t in cat_labels])
                elif cat == 'Responses':
                    responses.extend([t for t in selected_texts if t in cat_labels])

            cache_k = cache_key(discipline, subspec, symptoms, observations, responses, extra_note)
            cached_note = load_note_from_cache(cache_k)
            if cached_note:
                note = cached_note
            else:
                prompt = PROMPT_TEMPLATES.get(subspec)
                if not prompt:
                    note = f"No prompt template found for {subspec}."
                else:
                    try:
                        formatted_prompt = prompt.format(
                            symptoms="; ".join(symptoms) if symptoms else "None",
                            observations="; ".join(observations) if observations else "None",
                            responses="; ".join(responses) if responses else "None",
                            justification=extra_note or "Medical necessity per Medicare guidelines."
                        )
                        response = cohere_client.generate(
                            model='command-xlarge-nightly',
                            prompt=formatted_prompt,
                            max_tokens=300,
                            temperature=0.3,
                            stop_sequences=["--END--"]
                        )
                        note = response.generations[0].text.strip()
                        save_note_to_cache(cache_k, note)
                    except Exception as e:
                        note = f"Error generating note for {subspec}: {e}"
            result_dict[subspec] = note

            issues = []
            if "skilled" not in note.lower():
                issues.append(f"{subspec}: Missing 'skilled' justification.")
            if len(note) < 40:
                issues.append(f"{subspec}: Note content is very short.")
            if not issues:
                issues.append(f"{subspec}: No compliance issues detected.")
            compliance_notes.append("\n".join(issues))

        for subspec in selected_subspecs:
            t = threading.Thread(target=generate_note_for, args=(subspec,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        for subspec in selected_subspecs:
            combined_notes.append(f"--- {discipline} ({subspec}) ---\n{result_dict.get(subspec, '')}\n")

        self.generated_notes_box.setPlainText("\n".join(combined_notes))
        self.suggestions_box.setPlainText("\n\n".join(compliance_notes))

    def handle_tumble_notes(self):
        current_text = self.generated_notes_box.toPlainText()
        alternatives = [
            f"{current_text}\n\n(Alternative phrasing 1)",
            f"{current_text}\n\n(Alternative phrasing 2)",
            f"{current_text}\n\n(Alternative phrasing 3)",
        ]
        choice, ok = QInputDialog.getItem(self, "Choose Alternative",
                                          "Select a rephrased version:", alternatives, 0, False)
        if ok and choice:
            self.generated_notes_box.setPlainText(choice)

if __name__ == "__main__":
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)
    app = QApplication(sys.argv)
    login = LoginWindow()
    login.show()
    sys.exit(app.exec_())
s