import hashlib
import os
import random
import string
from flask import Flask, jsonify, render_template_string, request
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "replace-io-secret-key")

socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

MAX_PLAYERS_PER_ROOM = 2

CATEGORIES = {
    "an": {
        "icon": "🐾",
        "color": "sky",
        "ar": "حيوانات",
        "en": "Animals",
        "items": [
            ("🦁", "أسد", "Lion"),
            ("🐘", "فيل", "Elephant"),
            ("🐧", "بطريق", "Penguin"),
            ("🐪", "جمل", "Camel"),
            ("🦒", "زرافة", "Giraffe"),
            ("🐬", "دولفين", "Dolphin"),
            ("🦅", "نسر", "Eagle"),
            ("🐢", "سلحفاة", "Turtle"),
            ("🦈", "قرش", "Shark"),
            ("🐒", "قرد", "Monkey"),
            ("🦉", "بومة", "Owl"),
            ("🐼", "باندا", "Panda"),
        ],
    },
    "fd": {
        "icon": "🍔",
        "color": "orange",
        "ar": "أكل",
        "en": "Food",
        "items": [
            ("🍕", "بيتزا", "Pizza"),
            ("🍔", "برجر", "Burger"),
            ("🍣", "سوشي", "Sushi"),
            ("🌮", "تاكو", "Taco"),
            ("🍫", "شوكولاتة", "Chocolate"),
            ("🍉", "بطيخ", "Watermelon"),
            ("🥙", "شاورما", "Shawarma"),
            ("🍟", "بطاطس مقلية", "Fries"),
            ("🍦", "آيس كريم", "Ice cream"),
            ("🥞", "بان كيك", "Pancakes"),
            ("🍗", "دجاج مقلي", "Fried chicken"),
            ("🍩", "دونات", "Donut"),
        ],
    },
    "co": {
        "icon": "🌍",
        "color": "teal",
        "ar": "دول",
        "en": "Countries",
        "items": [
            ("🇸🇦", "السعودية", "Saudi Arabia"),
            ("🇪🇬", "مصر", "Egypt"),
            ("🇯🇴", "الأردن", "Jordan"),
            ("🇯🇵", "اليابان", "Japan"),
            ("🇧🇷", "البرازيل", "Brazil"),
            ("🇫🇷", "فرنسا", "France"),
            ("🇹🇷", "تركيا", "Turkey"),
            ("🇺🇸", "أمريكا", "USA"),
            ("🇮🇹", "إيطاليا", "Italy"),
            ("🇩🇪", "ألمانيا", "Germany"),
            ("🇦🇪", "الإمارات", "UAE"),
            ("🇲🇦", "المغرب", "Morocco"),
        ],
    },
    "fb": {
        "icon": "⚽",
        "color": "lime",
        "ar": "أندية كورة",
        "en": "Football clubs",
        "items": [
            ("⚽", "ريال مدريد", "Real Madrid"),
            ("⚽", "برشلونة", "Barcelona"),
            ("⚽", "الهلال", "Al-Hilal"),
            ("⚽", "النصر", "Al-Nassr"),
            ("⚽", "الأهلي", "Al-Ahly"),
            ("⚽", "الزمالك", "Zamalek"),
            ("⚽", "مان يونايتد", "Man United"),
            ("⚽", "ليفربول", "Liverpool"),
            ("⚽", "بايرن ميونخ", "Bayern Munich"),
            ("⚽", "باريس سان جيرمان", "PSG"),
            ("⚽", "يوفنتوس", "Juventus"),
            ("⚽", "الاتحاد", "Al-Ittihad"),
        ],
    },
    "gm": {
        "icon": "🎮",
        "color": "violet",
        "ar": "ألعاب",
        "en": "Games",
        "items": [
            ("🎮", "ماين كرافت", "Minecraft"),
            ("🎮", "فورت نايت", "Fortnite"),
            ("🎮", "ببجي", "PUBG"),
            ("🎮", "فيفا", "FIFA"),
            ("🎮", "جي تي إيه", "GTA"),
            ("👾", "أمونج أس", "Among Us"),
            ("🧱", "روبلوكس", "Roblox"),
            ("🍄", "ماريو", "Mario"),
            ("🟡", "باك مان", "Pac-Man"),
            ("🟦", "تتريس", "Tetris"),
            ("🛡️", "كلاش أوف كلانس", "Clash of Clans"),
            ("🔫", "كول أوف ديوتي", "Call of Duty"),
        ],
    },
    "ob": {
        "icon": "📦",
        "color": "pink",
        "ar": "أغراض",
        "en": "Objects",
        "items": [
            ("☂️", "مظلة", "Umbrella"),
            ("⏰", "منبه", "Alarm clock"),
            ("🔑", "مفتاح", "Key"),
            ("📱", "جوال", "Phone"),
            ("🪑", "كرسي", "Chair"),
            ("🎧", "سماعات", "Headphones"),
            ("🧲", "مغناطيس", "Magnet"),
            ("🕯️", "شمعة", "Candle"),
            ("🔦", "كشاف", "Flashlight"),
            ("🪞", "مرآة", "Mirror"),
            ("✂️", "مقص", "Scissors"),
            ("🎒", "شنطة ظهر", "Backpack"),
        ],
    },
}

# rooms[code] = {
#   "code": str,
#   "players": {
#       sid: {
#           "sid": str,
#           "name": str,
#           "joined_at": int,
#           "state": dict
#       }
#   }
# }
rooms = {}


def generate_room_code(length=4):
    alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
    while True:
        code = "".join(random.choice(alphabet) for _ in range(length))
        if code not in rooms:
            return code


def deterministic_seed(text):
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def pick_cards_for_round(room_code, round_num, category_key):
    pool = []
    keys = list(CATEGORIES.keys()) if category_key == "ll" else [category_key]
    for key in keys:
        cat = CATEGORIES.get(key)
        if cat:
            pool.extend(cat["items"])

    if len(pool) < 2:
        pool = CATEGORIES["an"]["items"]

    rng = random.Random(deterministic_seed(f"{room_code}:{round_num}:{category_key}"))
    shuffled = list(pool)
    rng.shuffle(shuffled)
    return [list(shuffled[0]), list(shuffled[1])]


def serialize_room(room_code):
    room = rooms.get(room_code)
    if not room:
        return {"code": room_code, "players": []}

    ordered = sorted(
        room["players"].values(),
        key=lambda p: (p.get("joined_at", 0), p.get("sid", "")),
    )[:MAX_PLAYERS_PER_ROOM]

    return {
        "code": room_code,
        "players": [
            {
                "sid": p["sid"],
                "name": p["name"],
                "joined_at": p["joined_at"],
                "state": p["state"],
            }
            for p in ordered
        ],
    }


CLIENT_HTML = r"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <title>REPLACE.io — Python Online</title>
  <script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
  <style>
    :root{
      --paper:#f6f8ff;--grid:#d9e1f6;--card:#ffffff;--card2:#eaf0ff;
      --ink:#131a35;--ink2:#4a5476;--pop:#ffd23f;--lime:#5be37d;
      --pink:#ff6b8b;--sky:#5cc2ff;--orange:#ff9f43;--red:#ff5a4d;
    }
    *{box-sizing:border-box}
    body{
      margin:0;min-height:100vh;color:var(--ink);
      font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
      background-color:var(--paper);
      background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);
      background-size:32px 32px;
      padding:20px;
    }
    .wrap{max-width:640px;margin:0 auto}
    .box{
      background:var(--card);border:2.5px solid var(--ink);border-radius:18px;
      padding:18px;margin-bottom:14px;box-shadow:4px 4px 0 var(--ink);
    }
    h1,h2,h3{margin:0 0 10px}
    .row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
    input,select,button{
      font:inherit;border:2px solid var(--ink);border-radius:12px;padding:10px 14px;
    }
    input,select{background:var(--card2);color:var(--ink);flex:1;min-width:120px}
    button{background:var(--pop);color:var(--ink);font-weight:700;cursor:pointer;box-shadow:0 3px 0 var(--ink)}
    button:active{transform:translateY(2px);box-shadow:none}
    button.sky{background:var(--sky)}
    button.lime{background:var(--lime)}
    button.red{background:var(--red)}
    .code-badge{
      display:inline-block;background:var(--pop);border:2px solid var(--ink);
      border-radius:10px;padding:4px 12px;font-weight:800;letter-spacing:3px;direction:ltr;
    }
    .cards{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0}
    .card-slot{
      border:2px solid var(--ink);border-radius:14px;padding:14px;text-align:center;
      background:var(--card2);
    }
    .card-slot.hidden-card{background:repeating-linear-gradient(45deg,var(--pink) 0 8px,#ffa8bc 8px 16px)}
    .em{font-size:2.6rem;display:block;margin-bottom:6px}
    .log{
      height:200px;overflow-y:auto;background:var(--card2);border:2px solid var(--ink);
      border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:6px;margin:10px 0;
    }
    .msg{padding:6px 10px;border-radius:10px;border:1.5px solid var(--ink);max-width:85%;background:#fff}
    .msg.me{align-self:flex-start;background:var(--sky)}
    .msg.op{align-self:flex-end;background:#fff}
    .muted{color:var(--ink2);font-size:.9rem}
  </style>
</head>
<body>
<div class="wrap">
  <div class="box">
    <h1>REPLACE.io — خادم Python أونلاين</h1>
    <p class="muted">يعمل عبر Flask + SocketIO بشكل مستقل على Render.</p>
    <div id="status-bar" class="muted">الحالة: جاري الاتصال...</div>
  </div>

  <div id="lobby" class="box">
    <h2>دخول أو إنشاء غرفة</h2>
    <div class="row" style="margin-bottom:10px">
      <input id="player-name" placeholder="اسمك (اختياري)" maxlength="14">
    </div>
    <div class="row" style="margin-bottom:10px">
      <button class="lime" onclick="createRoom()">إنشاء غرفة جديدة</button>
    </div>
    <div class="row">
      <input id="room-code-input" placeholder="كود الغرفة (4 أحرف)" maxlength="4" style="text-transform:uppercase;direction:ltr;text-align:center">
      <button class="sky" onclick="joinRoom()">دخول الغرفة</button>
    </div>
    <p id="lobby-error" style="color:#b81d2b;font-weight:700;margin-top:8px"></p>
  </div>

  <div id="game-area" class="box" style="display:none">
    <div class="row" style="justify-content:space-between;margin-bottom:10px">
      <div>الغرفة: <span id="room-code-display" class="code-badge">----</span></div>
      <button class="red" onclick="leaveCurrentRoom()">خروج</button>
    </div>
    <div id="room-info" class="muted">بانتظار اللاعب الثاني...</div>

    <div id="picker-box" style="display:none;margin-top:12px">
      <h3>اختر فئة الجولة:</h3>
      <div class="row">
        <select id="category-select">
          <option value="ll">كل شيء (عشوائي)</option>
          <option value="an">حيوانات</option>
          <option value="fd">أكل</option>
          <option value="co">دول</option>
          <option value="fb">أندية كورة</option>
          <option value="gm">ألعاب</option>
          <option value="ob">أغراض</option>
        </select>
        <button class="lime" onclick="startRound()">ابدأ الجولة</button>
      </div>
    </div>

    <div id="play-box" style="display:none">
      <div class="cards">
        <div class="card-slot">
          <div class="muted">ورقة صاحبك (أنت تراها)</div>
          <span id="op-card-em" class="em">❓</span>
          <b id="op-card-name">---</b>
        </div>
        <div class="card-slot hidden-card">
          <div class="muted">ورقتك (مخفية عنك)</div>
          <span class="em">❓</span>
          <b>اسأل وخمّن!</b>
        </div>
      </div>

      <div id="chat-log" class="log"></div>

      <div class="row" style="margin-bottom:8px">
        <button onclick="sendQuick('أيوه')">أيوه</button>
        <button onclick="sendQuick('لا')">لا</button>
        <button onclick="sendQuick('يمكن')">يمكن</button>
        <button onclick="sendQuick('ما أدري')">ما أدري</button>
      </div>

      <div class="row">
        <input id="chat-input" placeholder="اكتب سؤال أو رد..." maxlength="120" onkeydown="if(event.key==='Enter')sendMessage()">
        <button class="sky" onclick="sendMessage()">إرسال</button>
      </div>
    </div>
  </div>
</div>

<script>
const socket = io({ transports: ["websocket", "polling"] });

let mySid = sessionStorage.getItem("py_replace_sid");
if (!mySid) {
  mySid = "u_" + Math.random().toString(36).slice(2, 10);
  sessionStorage.setItem("py_replace_sid", mySid);
}

let currentCode = "";
let playersList = [];
let myState = {
  round: 1,
  category: "",
  messages: [],
  score: 0
};

socket.on("connect", () => {
  document.getElementById("status-bar").textContent = "الحالة: متصل بخادم Python ✅";
});

socket.on("disconnect", () => {
  document.getElementById("status-bar").textContent = "الحالة: انقطع الاتصال، جاري المحاولة...";
});

socket.on("room_created", (data) => {
  enterRoomUI(data.code);
});

socket.on("room_error", (data) => {
  document.getElementById("lobby-error").textContent = data.message || "تعذر الدخول إلى الغرفة";
});

socket.on("room_state", (data) => {
  if (!data || data.code !== currentCode) return;
  playersList = data.players || [];
  renderRoom();
});

function getName() {
  return (document.getElementById("player-name").value || "").trim().slice(0, 14) || "لاعب";
}

function createRoom() {
  document.getElementById("lobby-error").textContent = "";
  myState = { round: 1, category: "", messages: [], score: 0 };
  socket.emit("create_room", {
    sid: mySid,
    name: getName(),
    joined_at: Date.now(),
    state: myState
  });
}

function joinRoom() {
  const code = (document.getElementById("room-code-input").value || "").trim().toUpperCase();
  if (!/^[A-Z0-9]{4}$/.test(code)) {
    document.getElementById("lobby-error").textContent = "الكود يجب أن يكون 4 أحرف أو أرقام";
    return;
  }
  document.getElementById("lobby-error").textContent = "";
  myState = { round: 1, category: "", messages: [], score: 0 };
  socket.emit("join_room", {
    code,
    sid: mySid,
    name: getName(),
    joined_at: Date.now(),
    state: myState
  });
  enterRoomUI(code);
}

function leaveCurrentRoom() {
  if (currentCode) {
    socket.emit("leave_room", { code: currentCode, sid: mySid });
  }
  currentCode = "";
  playersList = [];
  document.getElementById("game-area").style.display = "none";
  document.getElementById("lobby").style.display = "block";
}

function enterRoomUI(code) {
  currentCode = code;
  document.getElementById("room-code-display").textContent = code;
  document.getElementById("lobby").style.display = "none";
  document.getElementById("game-area").style.display = "block";
}

function pushState() {
  if (!currentCode) return;
  socket.emit("update_state", {
    code: currentCode,
    sid: mySid,
    name: getName(),
    state: myState
  });
}

function startRound() {
  const cat = document.getElementById("category-select").value;
  myState.category = cat;
  pushState();
}

function sendMessage() {
  const inp = document.getElementById("chat-input");
  const txt = (inp.value || "").trim();
  if (!txt) return;
  inp.value = "";
  sendQuick(txt);
}

function sendQuick(txt) {
  myState.messages = [...(myState.messages || []), { sender_sid: mySid, text: txt, ts: Date.now() }].slice(-30);
  pushState();
}

async function renderRoom() {
  const info = document.getElementById("room-info");
  const picker = document.getElementById("picker-box");
  const playBox = document.getElementById("play-box");

  if (playersList.length < 2) {
    info.textContent = "بانتظار انضمام اللاعب الثاني بالكود: " + currentCode;
    picker.style.display = "none";
    playBox.style.display = "none";
    return;
  }

  const p1 = playersList[0];
  const p2 = playersList[1];
  info.textContent = `اللاعبون: ${p1.name} ضد ${p2.name}`;

  const activeCategory = (p1.state && p1.state.category) || (p2.state && p2.state.category) || "";
  if (!activeCategory) {
    playBox.style.display = "none";
    picker.style.display = "block";
    return;
  }

  picker.style.display = "none";
  playBox.style.display = "block";

  const res = await fetch(`/api/cards?code=${encodeURIComponent(currentCode)}&round=${myState.round}&category=${encodeURIComponent(activeCategory)}`);
  const data = await res.json();
  const myIndex = playersList.findIndex(p => p.sid === mySid);
  const opCard = data.cards[myIndex === 0 ? 1 : 0] || ["❓", "---"];
  document.getElementById("op-card-em").textContent = opCard[0];
  document.getElementById("op-card-name").textContent = opCard[1];

  const allMsgs = [
    ...((p1.state && p1.state.messages) || []),
    ...((p2.state && p2.state.messages) || [])
  ].sort((a, b) => a.ts - b.ts);

  const log = document.getElementById("chat-log");
  log.innerHTML = "";
  allMsgs.forEach(m => {
    const div = document.createElement("div");
    div.className = "msg " + (m.sender_sid === mySid ? "me" : "op");
    div.textContent = m.text;
    log.appendChild(div);
  });
  log.scrollTop = log.scrollHeight;
}
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(CLIENT_HTML)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "active_rooms": len(rooms)})


@app.route("/api/cards")
def api_cards():
    code = (request.args.get("code") or "").strip().upper()[:4]
    round_num = int(request.args.get("round") or 1)
    category = (request.args.get("category") or "ll").strip()
    cards = pick_cards_for_round(code, round_num, category)
    return jsonify({"cards": cards})


@socketio.on("create_room")
def handle_create_room(payload):
    payload = payload or {}
    sid = str(payload.get("sid") or request.sid)
    code = generate_room_code(4)
    rooms[code] = {
        "code": code,
        "players": {
            sid: {
                "sid": sid,
                "name": str(payload.get("name") or "لاعب")[:14],
                "joined_at": int(payload.get("joined_at") or 0),
                "state": payload.get("state") or {},
            }
        },
    }
    join_room(code)
    emit("room_created", {"code": code})
    emit("room_state", serialize_room(code), room=code)


@socketio.on("join_room")
def handle_join_room(payload):
    payload = payload or {}
    code = str(payload.get("code") or "").strip().upper()[:4]
    sid = str(payload.get("sid") or request.sid)

    if not code or code not in rooms:
        emit("room_error", {"message": "الكود غلط أو الغرفة غير موجودة ❌"})
        return

    room = rooms[code]
    if len(room["players"]) >= MAX_PLAYERS_PER_ROOM and sid not in room["players"]:
        emit("room_error", {"message": "الغرفة ممتلئة (لاعبان فقط) 🚫"})
        return

    room["players"][sid] = {
        "sid": sid,
        "name": str(payload.get("name") or "لاعب")[:14],
        "joined_at": int(payload.get("joined_at") or 0),
        "state": payload.get("state") or {},
    }
    join_room(code)
    emit("room_state", serialize_room(code), room=code)


@socketio.on("update_state")
def handle_update_state(payload):
    payload = payload or {}
    code = str(payload.get("code") or "").strip().upper()[:4]
    sid = str(payload.get("sid") or request.sid)

    room = rooms.get(code)
    if not room or sid not in room["players"]:
        return

    if "name" in payload:
        room["players"][sid]["name"] = str(payload["name"])[:14]
    if isinstance(payload.get("state"), dict):
        room["players"][sid]["state"] = payload["state"]

    emit("room_state", serialize_room(code), room=code)


@socketio.on("leave_room")
def handle_leave_room(payload):
    payload = payload or {}
    code = str(payload.get("code") or "").strip().upper()[:4]
    sid = str(payload.get("sid") or request.sid)

    room = rooms.get(code)
    if not room:
        return

    leave_room(code)
    room["players"].pop(sid, None)
    if not room["players"]:
        rooms.pop(code, None)
    else:
        emit("room_state", serialize_room(code), room=code)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port)
