from flask import Flask, render_template_string, request, jsonify
from datetime import datetime
import sqlite3
import os
import secrets

app = Flask(__name__)

# СЕКРЕТНЫЙ КЛЮЧ ДЛЯ АДМИНА (ЗАПОМНИ ЭТУ ХУЙНЮ)
ADMIN_TOKEN = "aspd"  # можешь поменять на любое слово

# ==================== БАЗА ДАННЫХ ====================
DB_NAME = "residents.db"


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS residents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER UNIQUE,
                name TEXT NOT NULL,
                school_number TEXT NOT NULL,
                role TEXT DEFAULT 'Гражданин',
                role_key TEXT DEFAULT 'citizen',
                desc TEXT DEFAULT 'Новый житель штата',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


init_db()

# ==================== ГРАДИЕНТЫ ====================
BG_GRADIENT = "linear-gradient(135deg, #0a0f1e 0%, #0a1a2a 50%, #0b2b3b 100%)"
CARD_GRADIENT = "linear-gradient(120deg, rgba(20,30,55,0.95), rgba(10,20,40,0.98))"
ACCENT_GRADIENT = "linear-gradient(90deg, #ffb347, #ffcc33)"

# ==================== ДАННЫЕ ШТАТА ====================
STATE_DATA = {
    "full_name": "Соединенные Штаты Школ Днепра",
    "short": "СШШД",
    "tgc_link": "https://t.me/uscdlol",
    "description": "⚡ Объединение лучших школ города Днепра.",
    "history": "СШШД — это братство школ Днепра. Началось с небольшой группы, а теперь это потужно комьюнити.",
    "achievements": [
        "💻 Запуск организации СШШД",
        "📱 Telegram‑канал СШШД",
        "🤝 Основатели 'Соединенных Штатов Школ Днепра'"
    ]
}


# ==================== API ДЛЯ БОТА ====================
@app.route('/api/add_resident', methods=['POST'])
def add_resident():
    try:
        data = request.get_json()

        tg_id = data.get('tg_id')
        name = data.get('name')
        school_number = data.get('school_number')

        if not tg_id or not name or not school_number:
            return jsonify({"error": "Missing fields"}), 400

        with sqlite3.connect(DB_NAME) as conn:
            existing = conn.execute("SELECT id FROM residents WHERE tg_id = ?", (tg_id,)).fetchone()
            if existing:
                return jsonify({"error": "User already registered"}), 409

            cursor = conn.execute(
                "INSERT INTO residents (tg_id, name, school_number) VALUES (?, ?, ?)",
                (tg_id, name, school_number)
            )
            resident_id = cursor.lastrowid

        return jsonify({
            "success": True,
            "message": f"Житель {name} добавлен!",
            "resident_id": resident_id
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== ПОЛУЧАЕМ ЖИТЕЛЕЙ ИЗ БД ====================
def get_residents_from_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        residents = conn.execute("""
            SELECT name, school_number, role, desc, created_at 
            FROM residents ORDER BY id DESC
        """).fetchall()

    result = []
    for r in residents:
        result.append({
            "name": r["name"],
            "school": r["school_number"],
            "role": r["role"],
            "role_key": "citizen",
            "desc": r["desc"] if r["desc"] else f"Житель школы {r['school_number']}",
            "created_at": r["created_at"]
        })
    return result


# ==================== ОСНОВНЫЕ ЖИТЕЛИ ====================
COMMAND_RESIDENTS = [
    {"name": "Ярик", "role": "Владелец", "role_key": "owner", "desc": "Главный стратег и лицо СШШД"},
    {"name": "Тимоха", "role": "Со-Владелец", "role_key": "co_owner", "desc": "Хелпует Ярику"},
    {"name": "Мишаня", "role": "Доверенный", "role_key": "trusted", "desc": "Мишаня"},
    {"name": "Анна", "role": "Доверенный", "role_key": "trusted", "desc": "Младший креатор"},
    {"name": "Остап", "role": "Доверенный", "role_key": "trusted", "desc": "Краш 109"},
    {"name": "Арина", "role": "Доверенный", "role_key": "trusted", "desc": "Креатор Сруналдо"}
]


# ==================== ПОДСЧЕТ ЦИФР ====================
def get_real_counts():
    trusted_count = len([r for r in COMMAND_RESIDENTS if r.get('role_key') == 'trusted'])

    with sqlite3.connect(DB_NAME) as conn:
        citizens_count = conn.execute("SELECT COUNT(*) FROM residents").fetchone()[0]

    return {
        "trusted": trusted_count,
        "citizens": citizens_count,
        "total": len(COMMAND_RESIDENTS) + citizens_count
    }


# ==================== HTML ШАБЛОН ====================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>СШШД DashBoard — Соединенные Штаты Школ Днепра</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Roboto, system-ui, sans-serif;
            background: {{ bg_gradient }};
            color: #f0f0f0;
            min-height: 100vh;
        }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .hero {
            background: {{ card_gradient }};
            border-radius: 2rem;
            padding: 2rem;
            margin-bottom: 2rem;
            text-align: center;
            border: 1px solid rgba(255,215,0,0.3);
            box-shadow: 0 20px 35px -15px rgba(0,0,0,0.5);
        }
        .hero h1 {
            font-size: 2.5rem;
            margin-bottom: 0.5rem;
        }
        .school-badge {
            display: inline-block;
            background: rgba(255,215,0,0.2);
            padding: 0.3rem 1rem;
            border-radius: 50px;
            margin: 1rem 0;
            font-size: 1.2rem;
            border: 1px solid #ffd700;
        }
        .school-badge span { color: #ffd700; font-weight: bold; font-size: 1.5rem; }
        .tg-button {
            display: inline-block;
            background: #1f8a4c;
            color: white;
            padding: 0.7rem 1.8rem;
            border-radius: 50px;
            text-decoration: none;
            font-weight: bold;
            margin-top: 1rem;
            transition: transform 0.2s;
        }
        .tg-button:hover { transform: scale(1.05); background: #166b3a; }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        .stat-card {
            background: {{ card_gradient }};
            border-radius: 1.5rem;
            padding: 1.2rem;
            text-align: center;
            border: 1px solid rgba(255,255,255,0.1);
        }
        .stat-number { font-size: 1.8rem; font-weight: bold; color: #ffd966; margin-bottom: 0.5rem; }
        .stat-label { font-size: 0.85rem; opacity: 0.8; }
        .search-section {
            background: {{ card_gradient }};
            border-radius: 1.5rem;
            padding: 1.5rem;
            margin-bottom: 2rem;
        }
        .search-box input {
            width: 100%;
            padding: 12px 20px;
            border-radius: 50px;
            border: none;
            background: rgba(255,255,255,0.1);
            color: #fff;
            font-size: 1rem;
            outline: none;
        }
        .search-box input:focus { background: rgba(255,255,255,0.2); border: 1px solid #ffd700; }
        .filters {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            justify-content: center;
            margin-top: 1rem;
        }
        .filter-btn {
            padding: 8px 20px;
            border-radius: 50px;
            border: none;
            background: rgba(255,255,255,0.1);
            color: #fff;
            cursor: pointer;
            transition: 0.2s;
        }
        .filter-btn:hover { background: rgba(255,255,255,0.2); }
        .filter-btn.active { background: {{ accent_gradient }}; color: #000; font-weight: bold; }
        .reset-btn { background: rgba(255,100,100,0.3); }
        .results-count { text-align: center; margin-top: 1rem; font-size: 0.85rem; opacity: 0.7; }
        .section {
            background: {{ card_gradient }};
            border-radius: 1.5rem;
            padding: 1.5rem;
            margin-bottom: 2rem;
        }
        .section h2 { border-left: 4px solid #ffd700; padding-left: 1rem; margin-bottom: 1rem; }
        .residents-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
            gap: 1rem;
            margin-top: 1rem;
        }
        .resident-card {
            background: rgba(255,255,255,0.05);
            border-radius: 1rem;
            padding: 1rem;
            transition: transform 0.2s;
        }
        .resident-card:hover { transform: translateX(5px); background: rgba(255,255,255,0.1); }
        .resident-name { font-size: 1.1rem; font-weight: bold; margin-bottom: 0.3rem; }
        .resident-school { font-size: 0.7rem; color: #ffd966; margin-bottom: 5px; }
        .resident-desc { font-size: 0.75rem; color: #aaa; }
        .role-badge {
            display: inline-block;
            background: rgba(255,215,0,0.2);
            padding: 2px 8px;
            border-radius: 20px;
            font-size: 0.7rem;
            margin-bottom: 5px;
        }
        .resident-tg-badge { font-size: 0.65rem; color: #1f8a4c; margin-top: 5px; }
        .achievements-list { list-style: none; padding-left: 0; }
        .achievements-list li { padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.1); }
        .footer { text-align: center; padding: 2rem; margin-top: 2rem; border-top: 1px solid rgba(255,255,255,0.1); font-size: 0.85rem; opacity: 0.7; }
        .no-results { text-align: center; padding: 2rem; color: #aaa; }
        @media (max-width: 768px) {
            .hero h1 { font-size: 1.5rem; }
            .stats-grid { grid-template-columns: repeat(2, 1fr); gap: 1rem; }
            .filter-btn { padding: 6px 12px; font-size: 0.8rem; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="hero">
            <h1>🏫 СШШД DashBoard</h1>
            <p>{{ state.description }}</p>
            <a href="{{ state.tgc_link }}" class="tg-button" target="_blank">📢 Официальный Telegram-канал СШШД</a>
        </div>

        <div class="stats-grid">
            <div class="stat-card"><div class="stat-number">Ярик</div><div class="stat-label">Основатель</div></div>
            <div class="stat-card"><div class="stat-number">Тимоха</div><div class="stat-label">Со-Владелец</div></div>
            <div class="stat-card"><div class="stat-number">🧐 {{ counts.trusted }}</div><div class="stat-label">Доверенные</div></div>
            <div class="stat-card"><div class="stat-number">👥 {{ counts.citizens }}</div><div class="stat-label">Граждане</div></div>
        </div>

        <div class="section"><h2>📖 История СШШД</h2><p>{{ state.history }}</p></div>
        <div class="section"><h2>🏆 Достижения</h2><ul class="achievements-list">{% for ach in state.achievements %}<li>✅ {{ ach }}</li>{% endfor %}</ul></div>

        <div class="search-section">
            <div class="search-box"><input type="text" id="searchInput" placeholder="🔍 Поиск по имени, школе..." onkeyup="filterResidents()"></div>
            <div class="filters">
                <button class="filter-btn active" data-role="all" onclick="setFilter('all')">🎯 Все</button>
                <button class="filter-btn" data-role="owner" onclick="setFilter('owner')">👑 Владельцы</button>
                <button class="filter-btn" data-role="trusted" onclick="setFilter('trusted')">⭐ Доверенные</button>
                <button class="filter-btn" data-role="citizen" onclick="setFilter('citizen')">👤 Граждане</button>
                <button class="filter-btn reset-btn" onclick="resetFilters()">🔄 Сбросить</button>
            </div>
            <div class="results-count" id="resultsCount"></div>
        </div>

        <div class="section">
            <h2>👥 Граждане СШШД</h2>
            <div class="residents-grid" id="residentsGrid">
                {% for r in command_residents %}
                <div class="resident-card" data-name="{{ r.name|lower }}" data-role="{{ r.role_key }}">
                    <div class="role-badge">{% if r.role_key == 'owner' %}👑 {{ r.role }}{% elif r.role_key == 'co_owner' %}🤑 {{ r.role }}{% elif r.role_key == 'trusted' %}⭐ {{ r.role }}{% else %}👤 {{ r.role }}{% endif %}</div>
                    <div class="resident-name">{{ r.name }}</div>
                    <div class="resident-desc">{{ r.desc }}</div>
                </div>
                {% endfor %}
                {% for r in db_residents %}
                <div class="resident-card" data-name="{{ r.name|lower }}" data-role="{{ r.role_key }}" data-school="{{ r.school }}">
                    <div class="role-badge">👤 {{ r.role }}</div>
                    <div class="resident-name">{{ r.name }}</div>
                    <div class="resident-school">🏫 Школа {{ r.school }}</div>
                    <div class="resident-desc">{{ r.desc }}</div>
                    <div class="resident-tg-badge">✅ Зарегистрирован через TG</div>
                </div>
                {% endfor %}
            </div>
            <div id="noResults" class="no-results" style="display: none;">😔 Никого не найдено</div>
        </div>

        <div class="footer">
            <p>🏫 СШШД DashBoard • Соединенные Штаты Школ Днепра</p>
            <p>© 2024 — {{ year }} | Все свои, чужих нет</p>
        </div>
    </div>

    <script>
        let currentFilter = 'all';
        let currentSearch = '';

        function filterResidents() {
            currentSearch = document.getElementById('searchInput').value.toLowerCase();
            applyFilters();
        }

        function setFilter(role) {
            currentFilter = role;
            document.querySelectorAll('.filter-btn').forEach(btn => {
                btn.classList.remove('active');
                if (btn.getAttribute('data-role') === role) btn.classList.add('active');
            });
            applyFilters();
        }

        function resetFilters() {
            currentFilter = 'all';
            currentSearch = '';
            document.getElementById('searchInput').value = '';
            document.querySelectorAll('.filter-btn').forEach(btn => {
                btn.classList.remove('active');
                if (btn.getAttribute('data-role') === 'all') btn.classList.add('active');
            });
            applyFilters();
        }

        function applyFilters() {
            const cards = document.querySelectorAll('.resident-card');
            let visibleCount = 0;

            cards.forEach(card => {
                const name = card.getAttribute('data-name');
                const role = card.getAttribute('data-role');
                const school = card.getAttribute('data-school') || '';

                let matchesFilter = false;
                if (currentFilter === 'all') matchesFilter = true;
                else if (currentFilter === 'owner') matchesFilter = (role === 'owner' || role === 'co_owner');
                else matchesFilter = (role === currentFilter);

                let matchesSearch = currentSearch === '' || name.includes(currentSearch) || school.includes(currentSearch);

                if (matchesFilter && matchesSearch) { card.style.display = 'block'; visibleCount++; }
                else { card.style.display = 'none'; }
            });

            document.getElementById('resultsCount').innerHTML = '🔍 Найдено: ' + visibleCount + ' человек';
            document.getElementById('noResults').style.display = visibleCount === 0 ? 'block' : 'none';
        }
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    db_residents = get_residents_from_db()
    counts = get_real_counts()
    return render_template_string(
        HTML_TEMPLATE,
        state=STATE_DATA,
        command_residents=COMMAND_RESIDENTS,
        db_residents=db_residents,
        counts=counts,
        bg_gradient=BG_GRADIENT,
        card_gradient=CARD_GRADIENT,
        accent_gradient=ACCENT_GRADIENT,
        year=datetime.now().year
    )

# ==================== АДМИН ПАНЕЛЬ ====================
@app.route('/admin')
def admin_panel():
    """Страница админа с бомжами"""
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        residents = conn.execute("SELECT * FROM residents ORDER BY id DESC").fetchall()
    
    # Генерируем HTML с таблицей бомжей
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Admin Panel — Бомжи СШШД</title>
        <style>
            body { font-family: monospace; background: #0a0f1e; color: #fff; padding: 20px; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { border: 1px solid #333; padding: 10px; text-align: left; }
            th { background: #ffb347; color: #000; }
            .delete-btn { background: #ff4444; color: white; border: none; padding: 5px 10px; cursor: pointer; border-radius: 5px; }
            .delete-btn:hover { background: #cc0000; }
            .token-form { margin-bottom: 20px; background: #1a1a2e; padding: 20px; border-radius: 10px; }
            input { padding: 8px; margin-right: 10px; background: #333; border: none; color: #fff; }
            button { background: #ffb347; border: none; padding: 8px 15px; cursor: pointer; border-radius: 5px; }
            .error { color: #ff4444; }
            .success { color: #00ff00; }
        </style>
    </head>
    <body>
        <h1>👑 Админ панель СШШД</h1>
        <div class="token-form">
            <form method="POST">
                <input type="text" name="token" placeholder="Введи админ токен" required>
                <button type="submit">Войти</button>
            </form>
        </div>
    </body>
    </html>
    """
    return html

@app.route('/admin', methods=['POST'])
def admin_login():
    token = request.form.get('token')
    if token != ADMIN_TOKEN:
        return """
        <!DOCTYPE html>
        <html>
        <head><meta charset="UTF-8"><title>Ошибка</title></head>
        <body style="background:#0a0f1e; color:#fff; padding:20px;">
            <h1 class="error">❌ НЕПРАВИЛЬНЫЙ ТОКЕН, ЕБЛАН!</h1>
            <a href="/admin" style="color:#ffb347;">Назад</a>
        </body>
        </html>
        """
    
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        residents = conn.execute("SELECT * FROM residents ORDER BY id DESC").fetchall()
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Admin Panel — Удаление бомжей</title>
        <style>
            body {{ font-family: monospace; background: #0a0f1e; color: #fff; padding: 20px; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
            th, td {{ border: 1px solid #333; padding: 10px; text-align: left; }}
            th {{ background: #ffb347; color: #000; }}
            .delete-form {{ display: inline; }}
            .delete-btn {{ background: #ff4444; color: white; border: none; padding: 5px 15px; cursor: pointer; border-radius: 5px; }}
            .delete-btn:hover {{ background: #cc0000; }}
            .logout {{ background: #666; padding: 5px 15px; text-decoration: none; color: white; border-radius: 5px; }}
            .stats {{ margin-bottom: 20px; padding: 10px; background: #1a1a2e; border-radius: 10px; }}
            .bombaz {{ color: #ff8888; }}
        </style>
    </head>
    <body>
        <h1>👑 Админ панель — Список бомжей</h1>
        <div class="stats">
            <strong>📊 Статистика:</strong> Всего бомжей: {len(residents)}
            <a href="/admin" style="margin-left: 20px;" class="logout">🚪 Выйти</a>
            <a href="/" style="margin-left: 10px;" class="logout">🏠 На сайт</a>
        </div>
        
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>TG ID</th>
                    <th>Имя</th>
                    <th>Школа</th>
                    <th>Дата реги</th>
                    <th>Действие</th>
                </tr>
            </thead>
            <tbody>
    """
    
    for r in residents:
        html += f"""
                <tr>
                    <td>{r['id']}</td>
                    <td>{r['tg_id']}</td>
                    <td>{r['name']}</td>
                    <td>{r['school_number']}</td>
                    <td>{r['created_at']}</td>
                    <td>
                        <form class="delete-form" method="POST" action="/admin/delete/{r['id']}" onsubmit="return confirm('Удалить бомжа {r['name']}?');">
                            <input type="hidden" name="token" value="{ADMIN_TOKEN}">
                            <button type="submit" class="delete-btn">🗑️ Удалить</button>
                        </form>
                    </td>
                </tr>
        """
    
    html += """
            </tbody>
        </table>
        <p class="bombaz" style="margin-top:20px;">⚠️ Удаление безвозвратно, епта!</p>
    </body>
    </html>
    """
    return html

@app.route('/admin/delete/<int:resident_id>', methods=['POST'])
def delete_resident(resident_id):
    token = request.form.get('token')
    if token != ADMIN_TOKEN:
        return "❌ Токен неверный, проваливай!", 403
    
    with sqlite3.connect(DB_NAME) as conn:
        # Сначала получим имя для красивого сообщения
        resident = conn.execute("SELECT name FROM residents WHERE id = ?", (resident_id,)).fetchone()
        if resident:
            conn.execute("DELETE FROM residents WHERE id = ?", (resident_id,))
            return f"""
            <!DOCTYPE html>
            <html>
            <head><meta charset="UTF-8"><meta http-equiv="refresh" content="2;url=/admin">
            <style>body{{background:#0a0f1e; color:#fff; padding:20px; font-family:monospace;}}</style>
            </head>
            <body>
            <h1 style="color:#00ff00;">✅ Бомж {resident['name']} удалён нахуй!</h1>
            <p>Перенаправление обратно в админку...</p>
            </body>
            </html>
            """
        else:
            return """
            <!DOCTYPE html>
            <html>
            <head><meta charset="UTF-8"><meta http-equiv="refresh" content="2;url=/admin">
            <style>body{{background:#0a0f1e; color:#fff; padding:20px; font-family:monospace;}}</style>
            </head>
            <body>
            <h1 style="color:#ff4444;">❌ Такого бомжа уже нет!</h1>
            </body>
            </html>
            """

@app.route('/admin/delete-all', methods=['POST'])
def delete_all_residents():
    token = request.form.get('token')
    if token != ADMIN_TOKEN:
        return "❌ Токен неверный!", 403
    
    with sqlite3.connect(DB_NAME) as conn:
        count = conn.execute("SELECT COUNT(*) FROM residents").fetchone()[0]
        conn.execute("DELETE FROM residents")
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="UTF-8"><meta http-equiv="refresh" content="3;url=/admin">
    <style>body{{background:#0a0f1e; color:#fff; padding:20px; font-family:monospace;}}</style>
    </head>
    <body>
    <h1 style="color:#ff4444;">💀 УДАЛЕНО ВСЕХ БОМЖЕЙ: {count} 💀</h1>
    <p>Чистота!</p>
    </body>
    </html>
    """
    
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
