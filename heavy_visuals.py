import os
import threading
import subprocess
from io import BytesIO
import requests
from PIL import Image
import customtkinter as ctk
import minecraft_launcher_lib as mclib

# Базовые настройки окна
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class HeavyVisualsLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("HeavyVisuals")
        self.geometry("950x600")
        self.resizable(False, False)

        # Путь для сохранения файлов игры (в папке пользователя)
        self.mc_dir = os.path.join(os.path.expanduser("~"), ".heavyvisuals")
        os.makedirs(os.path.join(self.mc_dir, "mods"), exist_ok=True)
        os.makedirs(os.path.join(self.mc_dir, "resourcepacks"), exist_ok=True)

        # Переменные состояния
        self.username_var = ctk.StringVar(value="Player")
        self.ram_var = ctk.IntVar(value=4)
        self.version_var = ctk.StringVar(value="1.20.4")
        self.theme_var = ctk.StringVar(value="Dark")
        self.accent_var = ctk.StringVar(value="Фиолетовый")
        self.search_type_var = ctk.StringVar(value="mod")

        # Палитра акцентов
        self.accents = {
            "Фиолетовый": ("#7B2CBF", "#5A189A"),
            "Изумрудный": ("#2D6A4F", "#1B4332"),
            "Огненный": ("#D90429", "#8D0801"),
            "Неоновый синий": ("#0077B6", "#023E8A")
        }

        self.setup_ui()
        self.load_versions()

    def setup_ui(self):
        # Сетка: боковое меню + основная область
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- БОКОВАЯ ПАНЕЛЬ ---
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)

        self.logo_label = ctk.CTkLabel(
            self.sidebar, text="HeavyVisuals", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(25, 30))

        self.btn_play_tab = self.create_nav_btn("Играть", 1, lambda: self.select_frame("play"))
        self.btn_modrinth_tab = self.create_nav_btn("Modrinth", 2, lambda: self.select_frame("modrinth"))
        self.btn_settings_tab = self.create_nav_btn("Настройки", 3, lambda: self.select_frame("settings"))

        self.status_label = ctk.CTkLabel(self.sidebar, text="Готов к запуску", text_color="gray", wraplength=180)
        self.status_label.grid(row=6, column=0, padx=15, pady=20)

        # --- ВКЛАДКА: ИГРАТЬ ---
        self.play_frame = ctk.CTkFrame(self, corner_radius=15)
        
        ctk.CTkLabel(self.play_frame, text="Добро пожаловать в HeavyVisuals", font=ctk.CTkFont(size=28, weight="bold")).pack(pady=(60, 10))
        ctk.CTkLabel(self.play_frame, text="Выберите версию и нажмите кнопку запуска", text_color="gray").pack(pady=(0, 40))

        # Поле ника
        ctk.CTkLabel(self.play_frame, text="Никнейм игрока:").pack()
        self.nick_entry = ctk.CTkEntry(self.play_frame, textvariable=self.username_var, width=260, height=38, justify="center")
        self.nick_entry.pack(pady=(5, 20))

        # Выбор версии
        ctk.CTkLabel(self.play_frame, text="Версия Minecraft:").pack()
        self.version_menu = ctk.CTkOptionMenu(self.play_frame, variable=self.version_var, values=["Загрузка..."], width=260, height=38)
        self.version_menu.pack(pady=(5, 30))

        # Прогресс-бар и кнопка запуска
        self.progress_bar = ctk.CTkProgressBar(self.play_frame, width=350)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=10)

        self.launch_btn = ctk.CTkButton(
            self.play_frame, text="ЗАПУСТИТЬ ИГРУ", width=260, height=50,
            font=ctk.CTkFont(size=16, weight="bold"), command=self.start_game_thread
        )
        self.launch_btn.pack(pady=20)

        # --- ВКЛАДКА: MODRINTH ---
        self.modrinth_frame = ctk.CTkFrame(self, corner_radius=15)
        
        top_bar = ctk.CTkFrame(self.modrinth_frame, fg_color="transparent")
        top_bar.pack(fill="x", padx=20, pady=15)

        self.search_entry = ctk.CTkEntry(top_bar, placeholder_text="Поиск на Modrinth (например: Sodium, Complementary)...", width=360, height=36)
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<Return>", lambda e: self.search_modrinth())

        self.type_selector = ctk.CTkSegmentedButton(
            top_bar, values=["Моды", "Ресурспаки"],
            command=self.on_type_change
        )
        self.type_selector.set("Моды")
        self.type_selector.pack(side="left", padx=(0, 10))

        self.search_btn = ctk.CTkButton(top_bar, text="Найти", width=90, height=36, command=self.search_modrinth)
        self.search_btn.pack(side="left")

        # Список результатов
        self.results_scroll = ctk.CTkScrollableFrame(self.modrinth_frame, width=660, height=480)
        self.results_scroll.pack(padx=20, pady=(0, 15), fill="both", expand=True)

        # --- ВКЛАДКА: НАСТРОЙКИ ---
        self.settings_frame = ctk.CTkFrame(self, corner_radius=15)
        
        ctk.CTkLabel(self.settings_frame, text="Настройки HeavyVisuals", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(30, 20))

        # Тема оформления
        ctk.CTkLabel(self.settings_frame, text="Режим темы (Светлая / Темная):").pack(pady=(10, 5))
        ctk.CTkSegmentedButton(
            self.settings_frame, values=["Dark", "Light"],
            variable=self.theme_var, command=self.change_theme
        ).pack(pady=(0, 20))

        # Акцентный цвет
        ctk.CTkLabel(self.settings_frame, text="Цветовой акцент интерфейса:").pack(pady=(10, 5))
        ctk.CTkOptionMenu(
            self.settings_frame, values=list(self.accents.keys()),
            variable=self.accent_var, command=self.change_accent, width=220
        ).pack(pady=(0, 20))

        # Выделение ОЗУ
        self.ram_label = ctk.CTkLabel(self.settings_frame, text=f"Выделено ОЗУ: {self.ram_var.get()} ГБ")
        self.ram_label.pack(pady=(10, 5))
        ctk.CTkSlider(
            self.settings_frame, from_=2, to=16, number_of_steps=14,
            variable=self.ram_var, command=lambda v: self.ram_label.configure(text=f"Выделено ОЗУ: {int(v)} ГБ"), width=260
        ).pack(pady=(0, 20))

        # Кнопка открытия папки игры
        ctk.CTkButton(
            self.settings_frame, text="Открыть папку игры (.heavyvisuals)",
            command=lambda: os.startfile(self.mc_dir) if os.name == 'nt' else subprocess.Popen(['xdg-open', self.mc_dir])
        ).pack(pady=20)

        # Применяем стандартный акцент и открываем главную вкладку
        self.change_accent("Фиолетовый")
        self.select_frame("play")
        self.search_modrinth() # Сразу загружаем популярное с Modrinth

    def create_nav_btn(self, text, row, command):
        btn = ctk.CTkButton(
            self.sidebar, text=text, height=40, corner_radius=8,
            fg_color="transparent", text_color=("gray10", "gray90"),
            anchor="w", font=ctk.CTkFont(size=15), command=command
        )
        btn.grid(row=row, column=0, padx=15, pady=5, sticky="ew")
        return btn

    def select_frame(self, name):
        self.play_frame.grid_forget()
        self.modrinth_frame.grid_forget()
        self.settings_frame.grid_forget()

        if name == "play":
            self.play_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        elif name == "modrinth":
            self.modrinth_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        elif name == "settings":
            self.settings_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

    def change_theme(self, new_theme):
        ctk.set_appearance_mode(new_theme)

    def change_accent(self, accent_name):
        fg, hover = self.accents[accent_name]
        self.launch_btn.configure(fg_color=fg, hover_color=hover)
        self.search_btn.configure(fg_color=fg, hover_color=hover)
        self.progress_bar.configure(progress_color=fg)
        self.version_menu.configure(fg_color=fg, button_color=hover)

    def load_versions(self):
        def task():
            try:
                versions = mclib.utils.get_version_list()
                releases = [v["id"] for v in versions if v["type"] == "release"][:25]
                self.version_menu.configure(values=releases)
                if releases:
                    self.version_var.set(releases[0])
            except Exception as e:
                self.status_label.configure(text=f"Ошибка версий: {e}")
        threading.Thread(target=task, daemon=True).start()

    def on_type_change(self, val):
        self.search_type_var.set("mod" if val == "Моды" else "resourcepack")
        self.search_modrinth()

    def search_modrinth(self):
        query = self.search_entry.get().strip()
        project_type = self.search_type_var.get()
        
        for widget in self.results_scroll.winfo_children():
            widget.destroy()

        loading = ctk.CTkLabel(self.results_scroll, text="Загрузка данных с Modrinth...")
        loading.pack(pady=20)

        def task():
            url = "https://modrinth.com"
            params = {
                "query": query,
                "facets": f'[["project_type:{project_type}"]]',
                "limit": 15
            }
            headers = {"User-Agent": "HeavyVisualsLauncher/1.0"}
            try:
                resp = requests.get(url, params=params, headers=headers, timeout=10).json()
                hits = resp.get("hits", [])
                self.after(0, lambda: self.render_modrinth_results(hits, project_type))
            except Exception as e:
                self.after(0, lambda: loading.configure(text=f"Ошибка сети: {e}"))

        threading.Thread(target=task, daemon=True).start()

    def render_modrinth_results(self, hits, project_type):
        for widget in self.results_scroll.winfo_children():
