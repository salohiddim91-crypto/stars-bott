import os
import asyncio
import logging
import sqlite3
from datetime import datetime
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# === 1. СОЗЛАМАЛАР (ШУ ЕРНИ ТЎЛДИРИНГ) ===
BOT_TOKEN = 9111970919:AAFJ-dVL4bt1a4i2ov-DqnLx3xxufKvYKh4
ADMIN_ID = 8390187319 
WEBAPP_URL = stars-bot-production-ef5bab87.up.railway.app

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# === 2. МАЪЛУМОТЛАР БАЗАСИ ===
conn = sqlite3.connect("shop.db", check_same_thread=False)
cursor = conn.cursor()
cursor.executescript("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    full_name TEXT,
    username TEXT,
    balance INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    product TEXT,
    amount INTEGER,
    cost INTEGER,
    profit INTEGER,
    status TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
INSERT OR IGNORE INTO settings (key, value) VALUES ('stars_stock', '1000');
INSERT OR IGNORE INTO settings (key, value) VALUES ('star_price', '230');
INSERT OR IGNORE INTO settings (key, value) VALUES ('star_cost', '195');
INSERT OR IGNORE INTO settings (key, value) VALUES ('card_number', '8600 0000 0000 0000');
""")
conn.commit()

# === 3. MINI APP (DO'KON + ADMIN PANEL) ===
HTML_APP = """<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Dilshod Stars Shop</title>
<script src="https://telegram.org"></script>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
  body { background: #0b0e14; color: #ffffff; padding: 16px; padding-bottom: 85px; }
  .card { background: #141923; border: 1px solid #1f2736; border-radius: 16px; padding: 16px; margin-bottom: 14px; }
  .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
  .badge { background: rgba(16, 185, 129, 0.15); color: #10b981; padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 14px; }
  .stat-box { background: #141923; border: 1px solid #1f2736; border-radius: 14px; padding: 14px; }
  .stat-title { color: #8b95a5; font-size: 12px; margin-bottom: 6px; }
  .stat-val { font-size: 18px; font-weight: 700; color: #fff; }
  .stat-sub { font-size: 11px; color: #10b981; margin-top: 4px; }
  .btn { width: 100%; background: linear-gradient(135deg, #2563eb, #1d4ed8); color: #fff; border: none; padding: 14px; border-radius: 12px; font-size: 15px; font-weight: 600; cursor: pointer; margin-top: 10px; }
  .btn:active { opacity: 0.85; }
  .input { width: 100%; background: #0b0e14; border: 1px solid #263042; color: #fff; padding: 12px; border-radius: 12px; font-size: 15px; margin-top: 8px; outline: none; }
  .pkg-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px; }
  .pkg { background: #0b0e14; border: 1px solid #263042; border-radius: 12px; padding: 12px; text-align: center; cursor: pointer; }
  .pkg.active { border-color: #3b82f6; background: rgba(59, 130, 246, 0.12); }
  .nav { position: fixed; bottom: 0; left: 0; right: 0; background: #111620; border-top: 1px solid #1f2736; display: flex; justify-content: space-around; padding: 10px 0; }
  .nav-item { color: #8b95a5; font-size: 12px; text-align: center; cursor: pointer; }
  .nav-item.active { color: #3b82f6; font-weight: 600; }
  .hidden { display: none; }
</style>
</head>
<body>

<div id="shop-view">
  <div class="header">
    <div>
      <h2 style="font-size: 18px;">⭐ Dilshod Stars Shop</h2>
      <span style="color:#8b95a5; font-size:12px;" id="user-name">Yuklanmoqda...</span>
    </div>
    <div class="badge" id="user-bal">0 so'm</div>
  </div>

  <div class="card">
    <div style="font-size: 14px; color: #8b95a5;">Kimga yuboramiz? (Username)</div>
    <input type="text" id="target-user" class="input" placeholder="@username">
    
    <div style="font-size: 14px; color: #8b95a5; margin-top: 14px;">Stars miqdorini tanlang:</div>
    <div class="pkg-grid" id="packages">
      <div class="pkg active" onclick="selectPkg(50, this)"><b>⭐ 50 Stars</b><br><span style="font-size:12px;color:#8b95a5;" id="p50">11,500 so'm</span></div>
      <div class="pkg" onclick="selectPkg(100, this)"><b>⭐ 100 Stars</b><br><span style="font-size:12px;color:#8b95a5;" id="p100">23,000 so'm</span></div>
      <div class="pkg" onclick="selectPkg(250, this)"><b>⭐ 250 Stars</b><br><span style="font-size:12px;color:#8b95a5;" id="p250">57,500 so'm</span></div>
      <div class="pkg" onclick="selectPkg(500, this)"><b>⭐ 500 Stars</b><br><span style="font-size:12px;color:#8b95a5;" id="p500">115,000 so'm</span></div>
    </div>

    <button class="btn" onclick="buyStars()">Xarid qilish</button>
  </div>

  <div class="card">
    <h3 style="font-size: 15px; margin-bottom: 6px;">💳 Hisobni to'ldirish</h3>
    <p style="font-size: 13px; color: #8b95a5;">Karta raqamiga to'lov qiling va chekni adminga yuboring:</p>
    <div style="background:#0b0e14; padding:10px; border-radius:10px; margin-top:8px; font-family:monospace; font-size:15px; text-align:center;" id="card-num">8600 0000 0000 0000</div>
  </div>
</div>

<div id="admin-view" class="hidden">
  <div class="header">
    <div>
      <h2 style="font-size: 18px;">🛠 Admin Panel</h2>
      <span style="color:#8b95a5; font-size:12px;">Boshqaruv va moliya</span>
    </div>
    <div class="badge">● Online</div>
  </div>

  <div class="card" style="border-color: #10b981;">
    <div class="stat-title">SOF FOYDA (UMUMIY)</div>
    <div class="stat-val" style="font-size: 24px; color: #10b981;" id="adm-profit">0 so'm</div>
    <div class="stat-sub" id="adm-orders-count">0 ta muvaffaqiyatli buyurtma</div>
  </div>

  <div class="grid-2">
    <div class="stat-box">
      <div class="stat-title">JAMI SAVDO</div>
      <div class="stat-val" id="adm-revenue">0 so'm</div>
    </div>
    <div class="stat-box">
      <div class="stat-title">TANNARX</div>
      <div class="stat-val" id="adm-cost">0 so'm</div>
    </div>
    <div class="stat-box">
      <div class="stat-title">FOYDALANUVCHILAR</div>
      <div class="stat-val" id="adm-users">0 ta</div>
    </div>
    <div class="stat-box">
      <div class="stat-title">ZAXIRA STARS</div>
      <div class="stat-val" id="adm-stock">0 ⭐</div>
    </div>
  </div>

  <div class="card">
    <h3 style="font-size: 15px; margin-bottom: 8px;">📋 Oxirgi buyurtmalar</h3>
    <div id="orders-list" style="font-size: 13px; color: #8b95a5;">Hozircha buyurtmalar yo'q</div>
  </div>
</div>

<div class="nav">
  <div class="nav-item active" onclick="switchTab('shop', this)">⭐ Stars</div>
  <div class="nav-item" onclick="switchTab('admin', this)" id="admin-tab">🛠 Statistika</div>
</div>

<script>
  const tg = window.Telegram.WebApp;
  tg.expand();
  const user = tg.initDataUnsafe?.user || {id: 0, first_name: "Mehmon", username: "user"};
  document.getElementById('user-name').innerText = user.first_name;
  if(user.username) document.getElementById('target-user').value = '@' + user.username;

  let selectedStars = 50;
  let starPrice = 230;

  function selectPkg(qty, el) {
    selectedStars = qty;
    document.querySelectorAll('.pkg').forEach(p => p.classList.remove('active'));
    el.classList.add('active');
  }

  function switchTab(tab, el) {
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    el.classList.add('active');
    if(tab === 'shop') {
      document.getElementById('shop-view').classList.remove('hidden');
      document.getElementById('admin-view').classList.add('hidden');
    } else {
      document.getElementById('shop-view').classList.add('hidden');
      document.getElementById('admin-view').classList.remove('hidden');
      loadAdmin();
    }
  }

  async function loadData() {
    const res = await fetch('/api/init?user_id=' + user.id);
    const data = await res.json();
    document.getElementById('user-bal').innerText = data.balance.toLocaleString() + " so'm";
    document.getElementById('card-num').innerText = data.card;
    starPrice = data.star_price;
    [50, 100, 250, 500].forEach(q => {
      document.getElementById('p' + q).innerText = (q * starPrice).toLocaleString() + " so'm";
    });
    if(window.location.pathname.includes('admin')) {
      switchTab('admin', document.getElementById('admin-tab'));
    }
  }

  async function loadAdmin() {
    const res = await fetch('/api/admin');
    const data = await res.json();
    document.getElementById('adm-profit').innerText = data.profit.toLocaleString() + " so'm";
    document.getElementById('adm-revenue').innerText = data.revenue.toLocaleString() + " so'm";
    document.getElementById('adm-cost').innerText = data.cost.toLocaleString() + " so'm";
    document.getElementById('adm-users').innerText = data.users + " ta";
    document.getElementById('adm-stock').innerText = data.stock + " ⭐";
    document.getElementById('adm-orders-count').innerText = data.orders_count + " ta buyurtma";
    if(data.orders.length > 0) {
      document.getElementById('orders-list').innerHTML = data.orders.map(o => 
        `<div style="padding:8px 0; border-bottom:1px solid #1f2736;">
          <b style="color:#fff;">${o[2]}</b> · ${o[3]} (${o[4].toLocaleString()} so'm) <span style="color:#10b981;float:right;">+${o[6].toLocaleString()}</span>
        </div>`
      ).join('');
    }
  }

  async function buyStars() {
