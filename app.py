from flask import Flask, render_template_string, request, jsonify
from datetime import datetime
import os
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

# ==================== ПОДКЛЮЧЕНИЕ К БД ====================
DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS residents (
                    id SERIAL PRIMARY KEY,
                    tg_id BIGINT UNIQUE,
                    name TEXT NOT NULL,
                    school_number TEXT,
                    role TEXT DEFAULT 'Гражданин',
                    role_key TEXT DEFAULT 'citizen',
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Добавляем владельцев если нет
            cur.execute("SELECT COUNT(*) FROM residents WHERE role_key IN ('owner', 'co_owner')")
            if cur.fetchone()[0] == 0:
                cur.execute("""
                    INSERT INTO residents (name, role, role_key, description) VALUES
                    ('Ярик', 'Владелец', 'owner', 'Главный стратег и лицо СШШД'),
                    ('Тимоха', 'Со-Владелец', 'co_owner', 'Хелпует Ярику')
                """)
            
            # Добавляем доверенных если нет
            cur.execute("SELECT COUNT(*) FROM residents WHERE role_key = 'trusted'")
            if cur.fetchone()[0] == 0:
                cur.execute("""
                    INSERT INTO residents (name, role, role_key, description) VALUES
                    ('Мишаня', 'Доверенный', 'trusted', 'Мишаня'),
                    ('Анна', 'Доверенный', 'trusted', 'Младший креатор'),
                    ('Остап', 'Доверенный', 'trusted', 'Краш 109'),
                    ('Арина', 'Доверенный', 'trusted', 'Креатор Сруналдо')
                """)
            
            conn.commit()

init_db()

# ==================== ГРАДИЕНТЫ ====================
BG_GRADIENT = "linear-gradient(135deg, #0a0f1e 0%, #0a1a2a 50%, #0b2b3b 100%)"
CARD_GRADIENT = "linear-gradient(120deg, rgba(20,30,55,0.95), rgba(10,20,40,0.98))"
ACCENT_GRADIENT = "linear-gradient(90deg, #ffb347, #ffcc33)"
ADMIN_TOKEN = os.environ.get('ADMIN_TOKEN', 'aspd')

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

# ==================== API ====================
@app.route('/api/add_resident', methods=['POST'])
def add_resident():
    try:
        data = request.get_json()
        tg_id = data.get('tg_id')
        name = data.get('name')
        school_number = data.get('school_number')
        role = data.get('role', 'Гражданин')
        role_key = data.get('role_key', 'citizen')
        description = data.get('description', 'Новый житель штата')
        
        if not name:
            return jsonify({"error": "Имя обязательно"}), 400
        
        with get_db() as conn:
            with conn.cursor() as cur:
                if tg_id:
                    cur.execute("SELECT id FROM residents WHERE tg_id = %s", (tg_id,))
                    if cur.fetchone():
                        return jsonify({"error": "User already registered"}), 409
                
                cur.execute("""
                    INSERT INTO residents (tg_id, name, school_number, role, role_key, description)
                    VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                """, (tg_id, name, school_number, role, role_key, description))
                resident_id = cur.fetchone()[0]
                conn.commit()
        
        return jsonify({"success": True, "message": f"{name} добавлен!", "id": resident_id}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/get_residents', methods=['GET'])
def get_residents():
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM residents ORDER BY id DESC")
            residents = cur.fetchall()
    return jsonify(residents)

@app.route('/api/remove_resident', methods=['DELETE'])
def remove_resident():
    try:
        data = request.get_json()
        admin_token = data.get('admin_token')
        resident_id = data.get('resident_id')
        tg_id = data.get('tg_id')
        
        if admin_token != ADMIN_TOKEN:
            return jsonify({"error": "Неверный токен"}), 403
        
        with get_db() as conn:
            with conn.cursor() as cur:
                if resident_id:
                    cur.execute("DELETE FROM residents WHERE id = %s RETURNING name", (resident_id,))
                elif tg_id:
                    cur.execute("DELETE FROM residents WHERE tg_id = %s RETURNING name", (tg_id,))
                else:
                    return jsonify({"error": "Нужен id или tg_id"}), 400
                
                deleted = cur.fetchone()
                if not deleted:
                    return jsonify({"error": "Не найден"}), 404
                
                conn.commit()
        
        return jsonify({"success": True, "message": f"Удалён {deleted[0]}"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/update_resident', methods=['PUT'])
def update_resident():
    try:
        data = request.get_json()
        admin_token = data.get('admin_token')
        resident_id = data.get('resident_id')
        
        if admin_token != ADMIN_TOKEN:
            return jsonify({"error": "Неверный токен"}), 403
        
        if not resident_id:
            return jsonify({"error": "Нужен resident_id"}), 400
        
        updates = []
        params = []
        
        for field in ['name', 'school_number', 'role', 'role_key', 'description']:
            if field in data:
                updates.append(f"{field} = %s")
                params.append(data[field])
        
        if not updates:
            return jsonify({"error": "Нет данных для обновления"}), 400
        
        params.append(resident_id)
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(f"UPDATE residents SET {', '.join(updates)} WHERE id = %s RETURNING name", params)
                updated = cur.fetchone()
                conn.commit()
        
        return jsonify({"success": True, "message": f"Обновлён {updated[0]}"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ==================== АДМИН ПАНЕЛЬ ====================
@app.route('/admin')
def admin_panel():
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM residents ORDER BY id DESC")
            residents = cur.fetchall()
    
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Admin Panel — СШШД</title>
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
            <h1 class="error">❌ НЕПРАВИЛЬНЫЙ ТОКЕН!</h1>
            <a href="/admin" style="color:#ffb347;">Назад</a>
        </body>
        </html>
        """
    
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM residents ORDER BY id DESC")
            residents = cur.fetchall()
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Admin Panel — Управление</title>
        <style>
            body {{ font-family: monospace; background: #0a0f1e; color: #fff; padding: 20px; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
            th, td {{ border: 1px solid #333; padding: 10px; text-align: left; }}
            th {{ background: #ffb347; color: #000; }}
            .delete-btn {{ background: #ff4444; color: white; border: none; padding: 5px 15px; cursor: pointer; border-radius: 5px; }}
            .delete-btn:hover {{ background: #cc0000; }}
            .logout {{ background: #666; padding: 5px 15px; text-decoration: none; color: white; border-radius: 5px; }}
            .stats {{ margin-bottom: 20px; padding: 10px; background: #1a1a2e; border-radius: 10px; }}
        </style>
    </head>
    <body>
        <h1>👑 Админ панель</h1>
        <div class="stats">
            <strong>📊 Статистика:</strong> Всего: {len(residents)}
            <a href="/admin" style="margin-left: 20px;" class="logout">🚪 Выйти</a>
            <a href="/" style="margin-left: 10px;" class="logout">🏠 На сайт</a>
        </div>
        
        <table>
            <thead>
                <tr><th>ID</th><th>TG ID</th><th>Имя</th><th>Школа</th><th>Роль</th><th>Описание</th><th>Действие</th></tr>
            </thead>
            <tbody>
    """
    
    for r in residents:
        html += f"""
            <tr>
                <td>{r['id']}</td>
                <td>{r['tg_id'] or '-'}</td>
                <td>{r['name']}</td>
                <td>{r['school_number'] or '-'}</td>
                <td>{r['role']}</td>
                <td>{r['description'] or '-'}</td>
                <td>
                    <form class="delete-form" method="POST" action="/admin/delete/{r['id']}" onsubmit="return confirm('Удалить?');">
                        <input type="hidden" name="token" value="{ADMIN_TOKEN}">
                        <button type="submit" class="delete-btn">🗑️ Удалить</button>
                    </form>
                </td>
            </tr>
        """
    
    html += """
            </tbody>
        </table>
    </body>
    </html>
    """
    return html

@app.route('/admin/delete/<int:resident_id>', methods=['POST'])
def delete_resident(resident_id):
    token = request.form.get('token')
    if token != ADMIN_TOKEN:
        return "❌ Токен неверный!", 403
    
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM residents WHERE id = %s RETURNING name", (resident_id,))
            deleted = cur.fetchone()
            conn.commit()
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="UTF-8"><meta http-equiv="refresh" content="2;url=/admin">
    <style>body{{background:#0a0f1e; color:#fff; padding:20px; font-family:monospace;}}</style>
    </head>
    <body>
    <h1 style="color:#00ff00;">✅ Удалён {deleted[0] if deleted else 'кто-то'}</h1>
    </body>
    </html>
    """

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
            grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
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
        .resident-name { font-size: 1.2rem; font-weight: bold; margin-bottom: 0.3rem; }
        .resident-school { font-size: 0.7rem; color: #ffd966; margin-bottom: 5px; }
        .resident-desc { font-size: 0.8rem; color: #aaa; line-height: 1.3; }
        .role-badge {
            display: inline-block;
            background: rgba(255,215,0,0.2);
            padding: 2px 10px;
            border-radius: 20px;
            font-size: 0.7rem;
            margin-bottom: 8px;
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
            <div class="stat-card"><div class="stat-number">👑 2</div><div class="stat-label">Владельцы</div></div>
            <div class="stat-card"><div class="stat-number">⭐ {{ counts.trusted }}</div><div class="stat-label">Доверенные</div></div>
            <div class="stat-card"><div class="stat-number">👤 {{ counts.citizens }}</div><div class="stat-label">Граждане</div></div>
            <div class="stat-card"><div class="stat-number">📦 {{ counts.total }}</div><div class="stat-label">Всего</div></div>
        </div>

        <div class="section"><h2>📖 История СШШД</h2><p>{{ state.history }}</p></div>
        <div class="section"><h2>🏆 Достижения</h2><ul class="achievements-list">{% for ach in state.achievements %}<li>✅ {{ ach }}</li>{% endfor %}</ul></div>

        <div class="search-section">
            <div class="search-box"><input type="text" id="searchInput" placeholder="🔍 Поиск по имени, школе, роли..." onkeyup="filterResidents()"></div>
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
                {% for r in residents %}
                <div class="resident-card" data-name="{{ r.name|lower }}" data-role="{{ r.role_key }}" data-school="{{ r.school_number|lower or '' }}">
                    <div class="role-badge">
                        {% if r.role_key == 'owner' %}👑 {{ r.role }}
                        {% elif r.role_key == 'co_owner' %}🤑 {{ r.role }}
                        {% elif r.role_key == 'trusted' %}⭐ {{ r.role }}
                        {% else %}👤 {{ r.role }}{% endif %}
                    </div>
                    <div class="resident-name">{{ r.name }}</div>
                    {% if r.school_number %}
                    <div class="resident-school">🏫 Школа {{ r.school_number }}</div>
                    {% endif %}
                    <div class="resident-desc">{{ r.description or '' }}</div>
                    {% if r.tg_id %}
                    <div class="resident-tg-badge">✅ Зарегистрирован через TG</div>
                    {% endif %}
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
                const school = card.getAttribute('data-school');

                let matchesFilter = false;
                if (currentFilter === 'all') matchesFilter = true;
                else if (currentFilter === 'owner') matchesFilter = (role === 'owner' || role === 'co_owner');
                else matchesFilter = (role === currentFilter);

                let matchesSearch = currentSearch === '' || 
                    (name && name.includes(currentSearch)) || 
                    (school && school.includes(currentSearch));

                if (matchesFilter && matchesSearch) { 
                    card.style.display = 'block'; 
                    visibleCount++; 
                } else { 
                    card.style.display = 'none'; 
                }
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
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM residents ORDER BY CASE role_key WHEN 'owner' THEN 1 WHEN 'co_owner' THEN 2 WHEN 'trusted' THEN 3 ELSE 4 END, id DESC")
            residents = cur.fetchall()
    
    owners = len([r for r in residents if r['role_key'] in ['owner', 'co_owner']])
    trusted = len([r for r in residents if r['role_key'] == 'trusted'])
    citizens = len([r for r in residents if r['role_key'] == 'citizen'])
    
    return render_template_string(
        HTML_TEMPLATE,
        state=STATE_DATA,
        residents=residents,
        counts={"owners": owners, "trusted": trusted, "citizens": citizens, "total": len(residents)},
        bg_gradient=BG_GRADIENT,
        card_gradient=CARD_GRADIENT,
        accent_gradient=ACCENT_GRADIENT,
        year=datetime.now().year
    )

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
