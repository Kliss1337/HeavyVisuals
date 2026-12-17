import os
import json
import threading
import subprocess
import requests
import customtkinter as ctk
import minecraft_launcher_lib as mclib

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class HeavyVisualsLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("HeavyVisuals")
        self.geometry("980x620")
        self.resizable(False, False)

        self.mc_dir = os.path.join(os.path.expanduser("~"), ".heavyvisuals")
        self.config_path = os.path.join(self.mc_dir, "config.json")
        os.makedirs(os.path.join(self.mc_dir, "mods"), exist_ok=True)
        os.makedirs(os.path.join(self.mc_dir, "resourcepacks"), exist_ok=True)
        os.makedirs(os.path.join(self.mc_dir, "shaderpacks"), exist_ok=True)

        self.config = self.load_config()

        self.username_var = ctk.StringVar(value=self.config.get("username", "Player"))
        self.ram_var = ctk.IntVar(value=self.config.get("ram", 4))
        self.version_var = ctk.StringVar(value=self.config.get("version", "1.20.4"))
        self.loader_var = ctk.StringVar(value=self.config.get("loader", "Fabric"))
        self.theme_var = ctk.StringVar(value=self.config.get("theme", "Dark"))
        self.accent_var = ctk.StringVar(value=self.config.get("accent", "Фиолетовый"))
        self.search_type_var = ctk.StringVar(value="mod")

        self.accents = {
            "Фиолетовый": ("#7B2CBF", "#5A189A"),
            "Изумрудный": ("#2D6A4F", "#1B4332"),
            "Огненный": ("#D90429", "#8D0801"),
            "Неоновый синий": ("#0077B6", "#023E8A"),
            "Золотой": ("#D97706", "#B45309")
        }

        ctk.set_appearance_mode(self.theme_var.get())
        self.setup_ui()
        self.load_versions()

    def load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def save_config(self):
        data = {
            "username": self.username_var.get().strip() or "Player",
            "ram": self.ram_var.get(),
            "version": self.version_var.get(),
            "loader": self.loader_var.get(),
            "theme": self.theme_var.get(),
            "accent": self.accent_var.get()
        }
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(6, weight=1)

        self.logo_label = ctk.CTkLabel(
            self.sidebar, text="HeavyVisuals",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(25, 30))

        self.create_nav_btn("Играть", 1, lambda: self.select_frame("play"))
        self.create_nav_btn("Heavy Мастерская", 2, lambda: self.select_frame("workshop"))
        self.create_nav_btn("Modrinth", 3, lambda: self.select_frame("modrinth"))
        self.create_nav_btn("Установлено", 4, lambda: self.select_frame("installed"))
        self.create_nav_btn("Настройки", 5, lambda: self.select_frame("settings"))

        self.status_label = ctk.CTkLabel(
            self.sidebar, text="Готов к запуску",
            text_color="gray", wraplength=180
        )
        self.status_label.grid(row=7, column=0, padx=15, pady=20)

        # Вкладка: Играть
        self.play_frame = ctk.CTkFrame(self, corner_radius=15)
        ctk.CTkLabel(
            self.play_frame, text="Добро пожаловать в HeavyVisuals",
            font=ctk.CTkFont(size=28, weight="bold")
        ).pack(pady=(50, 10))
        ctk.CTkLabel(
            self.play_frame,
            text="Настройте профиль, выберите ядро и запускайте игру",
            text_color="gray"
        ).pack(pady=(0, 30))

        ctk.CTkLabel(self.play_frame, text="Никнейм игрока:").pack()
        self.nick_entry = ctk.CTkEntry(
            self.play_frame, textvariable=self.username_var,
            width=280, height=38, justify="center"
        )
        self.nick_entry.pack(pady=(5, 15))

        row_ver = ctk.CTkFrame(self.play_frame, fg_color="transparent")
        row_ver.pack(pady=(5, 25))

        col1 = ctk.CTkFrame(row_ver, fg_color="transparent")
        col1.pack(side="left", padx=10)
        ctk.CTkLabel(col1, text="Версия Minecraft:").pack()
        self.version_menu = ctk.CTkOptionMenu(
            col1, variable=self.version_var,
            values=["Загрузка..."], width=150, height=38
        )
        self.version_menu.pack(pady=5)

        col2 = ctk.CTkFrame(row_ver, fg_color="transparent")
        col2.pack(side="left", padx=10)
        ctk.CTkLabel(col2, text="Ядро (Загрузчик):").pack()
        self.loader_menu = ctk.CTkOptionMenu(
            col2, variable=self.loader_var,
            values=["Fabric", "Vanilla"], width=150, height=38
        )
        self.loader_menu.pack(pady=5)

        self.progress_bar = ctk.CTkProgressBar(self.play_frame, width=360)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=10)

        self.launch_btn = ctk.CTkButton(
            self.play_frame, text="ЗАПУСТИТЬ ИГРУ", width=280, height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.start_game_thread
        )
        self.launch_btn.pack(pady=(15, 10))

        self.starter_btn = ctk.CTkButton(
            self.play_frame, text="Установить Visual-пак (Sodium + Iris + API)",
            width=280, height=34, fg_color="transparent", border_width=1,
            command=self.install_starter_pack
        )
        self.starter_btn.pack(pady=5)

        # Вкладка: Heavy Мастерская
        self.workshop_frame = ctk.CTkFrame(self, corner_radius=15)
        ctk.CTkLabel(
            self.workshop_frame, text="Heavy Мастерская — Готовые визуалы",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(pady=(20, 5))
        ctk.CTkLabel(
            self.workshop_frame,
            text="Рекомендуемые моды, шейдеры и ресурспаки под вашу версию",
            text_color="gray"
        ).pack(pady=(0, 15))

        self.workshop_scroll = ctk.CTkScrollableFrame(self.workshop_frame, width=680, height=480)
        self.workshop_scroll.pack(padx=20, pady=(0, 15), fill="both", expand=True)
        self.populate_workshop()

        # Вкладка: Modrinth
        self.modrinth_frame = ctk.CTkFrame(self, corner_radius=15)
        top_bar = ctk.CTkFrame(self.modrinth_frame, fg_color="transparent")
        top_bar.pack(fill="x", padx=20, pady=15)

        self.search_entry = ctk.CTkEntry(
            top_bar, placeholder_text="Поиск на Modrinth...",
            width=310, height=36
        )
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<Return>", lambda e: self.search_modrinth())

        self.type_selector = ctk.CTkSegmentedButton(
            top_bar, values=["Моды", "Ресурспаки", "Шейдеры"],
            command=self.on_type_change
        )
        self.type_selector.set("Моды")
        self.type_selector.pack(side="left", padx=(0, 10))

        self.search_btn = ctk.CTkButton(
            top_bar, text="Найти", width=80, height=36,
            command=self.search_modrinth
        )
        self.search_btn.pack(side="left")

        self.results_scroll = ctk.CTkScrollableFrame(self.modrinth_frame, width=680, height=480)
        self.results_scroll.pack(padx=20, pady=(0, 15), fill="both", expand=True)

        # Вкладка: Установлено
        self.installed_frame = ctk.CTkFrame(self, corner_radius=15)
        inst_top = ctk.CTkFrame(self.installed_frame, fg_color="transparent")
        inst_top.pack(fill="x", padx=20, pady=15)

        ctk.CTkLabel(
            inst_top, text="Установленные файлы",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(side="left")

        ctk.CTkButton(
            inst_top, text="Обновить список", width=130,
            command=self.refresh_installed
        ).pack(side="right")

        self.installed_scroll = ctk.CTkScrollableFrame(self.installed_frame, width=680, height=480)
        self.installed_scroll.pack(padx=20, pady=(0, 15), fill="both", expand=True)

        # Вкладка: Настройки
        self.settings_frame = ctk.CTkFrame(self, corner_radius=15)
        ctk.CTkLabel(
            self.settings_frame, text="Настройки HeavyVisuals",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(pady=(30, 20))

        ctk.CTkLabel(self.settings_frame, text="Режим темы (Светлая / Темная):").pack(pady=(10, 5))
        ctk.CTkSegmentedButton(
            self.settings_frame, values=["Dark", "Light"],
            variable=self.theme_var, command=self.change_theme
        ).pack(pady=(0, 20))

        ctk.CTkLabel(self.settings_frame, text="Цветовой акцент интерфейса:").pack(pady=(10, 5))
        ctk.CTkOptionMenu(
            self.settings_frame, values=list(self.accents.keys()),
            variable=self.accent_var, command=self.change_accent, width=220
        ).pack(pady=(0, 20))

        self.ram_label = ctk.CTkLabel(self.settings_frame, text=f"Выделено ОЗУ: {self.ram_var.get()} ГБ")
        self.ram_label.pack(pady=(10, 5))
        ctk.CTkSlider(
            self.settings_frame, from_=2, to=16, number_of_steps=14,
            variable=self.ram_var,
            command=lambda v: self.ram_label.configure(text=f"Выделено ОЗУ: {int(v)} ГБ"),
            width=260
        ).pack(pady=(0, 20))

        ctk.CTkButton(
            self.settings_frame, text="Открыть папку игры (.heavyvisuals)",
