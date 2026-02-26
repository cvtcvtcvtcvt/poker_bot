
import sqlite3
import datetime


class Database:



    def __init__(self):

        # Создаем файл poker.db в папке проекта
        self.conn = sqlite3.connect('poker.db')
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,     -- уникальный номер записи
                user_id INTEGER UNIQUE,                   -- Telegram ID пользователя
                username TEXT,                            -- юзернейм в Telegram
                full_name TEXT,                           -- ФИО
                birth_date TEXT,                          -- дата рождения
                nickname TEXT,                            -- покерный псевдоним
                reg_date TEXT,                            -- дата регистрации
                agreed BOOLEAN,                           -- согласие с регламентом
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- время создания записи
            )
        ''')
        self.conn.commit()

    def add_registration(self, user_id, username, full_name, birth_date, nickname, agreed=True):

        # Текущая дата и время в формате ДД.ММ.ГГГГ ЧЧ:ММ
        reg_date = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")

        try:
            self.cursor.execute('''
                INSERT OR REPLACE INTO registrations 
                (user_id, username, full_name, birth_date, nickname, reg_date, agreed)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, full_name, birth_date, nickname, reg_date, agreed))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Ошибка при сохранении в БД: {e}")
            return False

    def get_registration(self, user_id):

        self.cursor.execute('SELECT * FROM registrations WHERE user_id = ?', (user_id,))
        return self.cursor.fetchone()

    def get_all_registrations(self):

        self.cursor.execute('SELECT * FROM registrations ORDER BY created_at DESC')
        return self.cursor.fetchall()

    def check_registered(self, user_id):

        self.cursor.execute('SELECT user_id FROM registrations WHERE user_id = ?', (user_id,))
        return self.cursor.fetchone() is not None


db = Database()