#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced Instagram Follower Battle Arena with Mobile Support and Rectangular Arena
---------------------------------------------------------------------------------
• Enhanced with mobile support, rectangular arena, moving holes
• Mobile-responsive design for portrait/landscape viewing
• Selectable hole count with dynamic sizing
• Holes move automatically around arena perimeter
• Enhanced fullscreen mode hiding all UI elements
• Login and settings UI management improvements
"""
import io
import os
import json
from functools import lru_cache

import requests
from flask import Flask, request, jsonify, make_response, send_file
from PIL import Image

# --- Instagram (instagrapi) ---
try:
    from instagrapi import Client
    from instagrapi.exceptions import LoginRequired
except Exception:
    Client = None  # Package not available, show warning in HTML

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

# Simple global session (demo). Use file/DB for production.
IG = None
SESSION_PATH = "ig_session.json"


def load_session():
    global IG
    if Client is None:
        return
    cl = Client()
    if os.path.exists(SESSION_PATH):
        try:
            cl.load_settings(SESSION_PATH)
        except Exception:
            pass
    IG = cl


def save_session():
    if IG is not None:
        try:
            IG.dump_settings(SESSION_PATH)
        except Exception:
            pass


load_session()


@app.after_request
def add_headers(resp):
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    return resp


@app.get("/")
def index():
    need_pkg = Client is None
    html = f"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no"/>
<title>Instagram Follower Battle Arena</title>
<link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
<link href="https://cdnjs.cloudflare.com/ajax/libs/feather-icons/4.29.0/feather.min.css" rel="stylesheet">
<style>
  :root {{
    --arena-bg: #0e1423;
    --arena-border: #22304a;
    --hole-color: #0b0b0b;
    --player-border: #6ee7b7;
    --winner-bg: rgba(0,0,0,0.8);
  }}
  
  html, body {{
    margin: 0;
    height: 100%;
    overflow: hidden;
    font-family: ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  }}
  
  .app-container {{
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: var(--bs-dark);
  }}
  
  /* Login Panel */
  .login-panel {{
    padding: 1rem;
    border-bottom: 1px solid var(--bs-border-color);
    background: var(--bs-body-bg);
  }}
  
  .login-panel.hidden {{
    display: none;
  }}
  
  /* Settings Panel */
  .settings-panel {{
    padding: 1rem;
    border-bottom: 1px solid var(--bs-border-color);
    background: var(--bs-body-bg);
  }}
  
  .settings-panel.hidden {{
    display: none;
  }}
  
  /* Game Container */
  .game-container {{
    flex: 1;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #000000;
    overflow: hidden;
  }}
  
  .game-canvas {{
    display: block;
    max-width: 100%;
    max-height: 100%;
    border-radius: 8px;
  }}
  
  /* Fullscreen mode */
  .app-container.fullscreen {{
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    z-index: 9999;
  }}
  
  .app-container.fullscreen .login-panel,
  .app-container.fullscreen .settings-panel {{
    display: none !important;
  }}
  
  .app-container.fullscreen .game-container {{
    width: 100vw;
    height: 100vh;
  }}
  
  /* Mobile Responsive */
  @media (max-width: 768px) {{
    .login-panel .row,
    .settings-panel .row {{
      flex-direction: column;
      gap: 0.5rem;
    }}
    
    .login-panel .col-auto,
    .settings-panel .col-auto {{
      width: 100%;
    }}
    
    .settings-row {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.5rem;
    }}
    
    .settings-row.single {{
      grid-template-columns: 1fr;
    }}
  }}
  
  /* Portrait mode adjustments */
  @media (orientation: portrait) and (max-width: 768px) {{
    .game-canvas {{
      width: 95vw;
      height: auto;
    }}
  }}
  
  /* Landscape mode adjustments */
  @media (orientation: landscape) and (max-width: 768px) {{
    .game-canvas {{
      height: 85vh;
      width: auto;
    }}
  }}
  
  /* Toast notifications */
  .toast-container {{
    position: fixed;
    top: 1rem;
    right: 1rem;
    z-index: 1000;
  }}
  
  /* Winner overlay */
  .winner-overlay {{
    position: absolute;
    inset: 0;
    display: none;
    align-items: center;
    justify-content: center;
    flex-direction: column;
    gap: 1rem;
    background: var(--winner-bg);
    backdrop-filter: blur(8px);
    z-index: 100;
  }}
  
  .winner-overlay.show {{
    display: flex;
  }}
  
  .winner-avatar {{
    width: 120px;
    height: 120px;
    border-radius: 50%;
    border: 3px solid var(--player-border);
    object-fit: cover;
    background: #000;
  }}
  
  .winner-username {{
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--bs-light);
    text-align: center;
  }}
  
  /* Settings controls styling */
  .form-control, .form-select {{
    background-color: var(--bs-dark);
    border-color: var(--bs-border-color);
    color: var(--bs-light);
  }}
  
  .form-control:focus, .form-select:focus {{
    background-color: var(--bs-dark);
    border-color: var(--bs-primary);
    color: var(--bs-light);
    box-shadow: 0 0 0 0.25rem rgba(var(--bs-primary-rgb), 0.25);
  }}
  
  /* Recording animation */
  .recording-icon {{
    animation: recording-pulse 1s ease-in-out infinite;
  }}
  
  @keyframes recording-pulse {{
    0%, 100% {{ opacity: 1; transform: scale(1); }}
    50% {{ opacity: 0.5; transform: scale(1.1); }}
  }}
</style>
</head>
<body>
<div class="app-container" id="appContainer">
  <!-- Login Panel -->
  <div class="login-panel" id="loginPanel">
    <div class="container-fluid">
      <div class="row g-3 align-items-center">
        <div class="col-auto">
          <input type="text" class="form-control" id="igUsername" placeholder="Instagram kullanıcı adı">
        </div>
        <div class="col-auto">
          <input type="password" class="form-control" id="igPassword" placeholder="Şifre">
        </div>
        <div class="col-auto">
          <button class="btn btn-primary" id="loginBtn">
            <i data-feather="log-in"></i> Giriş Yap
          </button>
        </div>
        <div class="col">
          <small class="text-muted" id="loginHint">
            {('⚠️ instagrapi kurulu değil → Replit shell: poetry add instagrapi' if need_pkg else 'Instagram hesabınızla giriş yapın')}
          </small>
        </div>
      </div>
    </div>
  </div>

  <!-- Settings Panel -->
  <div class="settings-panel" id="settingsPanel">
    <div class="container-fluid">
      <!-- First Row: Background Image -->
      <div class="row g-2 align-items-center mb-2">
        <div class="col-6">
          <label class="form-label small mb-1">Arena Arka Plan:</label>
          <input type="file" class="form-control form-control-sm" id="arenaBackground" accept="image/*">
        </div>
        <div class="col-6 d-flex align-items-end justify-content-end">
          <button class="btn btn-success" id="startBtn" disabled>
            <i data-feather="play"></i> BAŞLAT
          </button>
        </div>
      </div>
      
      <!-- Second Row: Settings -->
      <div class="row g-2 align-items-center">
        <div class="col-auto">
          <label class="form-label small mb-1">Genişlik:</label>
          <input type="number" class="form-control form-control-sm" id="arenaWidth" value="900" min="600" max="1600" style="width: 85px;">
        </div>
        <div class="col-auto">
          <label class="form-label small mb-1">Yükseklik:</label>
          <input type="number" class="form-control form-control-sm" id="arenaHeight" value="600" min="400" max="1200" style="width: 85px;">
        </div>
        <div class="col-auto">
          <label class="form-label small mb-1">Oyuncu:</label>
          <input type="number" class="form-control form-control-sm" id="playerSize" value="48" min="20" max="120" style="width: 70px;">
        </div>
        <div class="col-auto">
          <label class="form-label small mb-1">Diken Sayı:</label>
          <input type="number" class="form-control form-control-sm" id="spikeCount" value="4" min="1" max="100" style="width: 70px;">
        </div>
        <div class="col-auto">
          <label class="form-label small mb-1">Diken Boy:</label>
          <input type="number" class="form-control form-control-sm" id="spikeSize" value="30" min="15" max="80" style="width: 70px;">
        </div>
        <div class="col-auto">
          <label class="form-label small mb-1">Diken Renk:</label>
          <input type="color" class="form-control form-control-color form-control-sm" id="spikeColor" value="#ff0000" style="width: 60px; height: 32px;">
        </div>
        <div class="col-auto">
          <label class="form-label small mb-1">Hız:</label>
          <input type="number" class="form-control form-control-sm" id="gameSpeed" value="1.0" step="0.1" min="0.5" max="3.0" style="width: 65px;">
        </div>
        <div class="col-auto">
          <div class="form-check">
            <input class="form-check-input" type="checkbox" id="fullscreenMode">
            <label class="form-check-label small" for="fullscreenMode">
              Tam Ekran
            </label>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- Game Container -->
  <div class="game-container" id="gameContainer">
    <canvas class="game-canvas" id="gameCanvas"></canvas>
    
    <!-- Winner Overlay -->
    <div class="winner-overlay" id="winnerOverlay">
      <img class="winner-avatar" id="winnerAvatar" alt="winner">
      <div class="winner-username" id="winnerUsername"></div>
      <div class="d-flex gap-2 mt-3 flex-wrap justify-content-center">
        <button class="btn btn-success" id="restartBtn">
          <i data-feather="play"></i> Yeniden Başlat
        </button>
        <button class="btn btn-outline-light" id="backToSettingsBtn">
          <i data-feather="settings"></i> Ayarlara Dön
        </button>
        <div id="recordingStatus" class="btn btn-outline-danger" style="display: none;">
          <i data-feather="circle" class="recording-icon"></i> Kayıt Alınıyor...
        </div>
        <a id="downloadLink" class="btn btn-success" style="display: none;" download="oyun-kaydi.mp4">
          <i data-feather="download"></i> Kaydı İndir
        </a>
      </div>
    </div>
  </div>

  <!-- Toast Container -->
  <div class="toast-container" id="toastContainer"></div>
</div>

<script src="https://cdn.jsdelivr.net/npm/feather-icons/dist/feather.min.js"></script>
<script>
// Initialize Feather icons
feather.replace();

// Game state
let gameState = {{
  loggedIn: false,
  running: false,
  players: [],
  spikes: [],
  arena: {{ width: 900, height: 600 }},
  arenaBackground: null,
  settings: {{
    playerDiameter: 48,
    spikeCount: 4,
    spikeSize: 30,
    spikeColor: '#ff0000',
    gameSpeed: 1.0,
    fullscreen: false
  }},
  lastTimestamp: 0,
  recording: {{
    mediaRecorder: null,
    chunks: [],
    isRecording: false,
    stream: null
  }}
}};

// DOM elements
const elements = {{
  appContainer: document.getElementById('appContainer'),
  loginPanel: document.getElementById('loginPanel'),
  settingsPanel: document.getElementById('settingsPanel'),
  gameContainer: document.getElementById('gameContainer'),
  canvas: document.getElementById('gameCanvas'),
  ctx: document.getElementById('gameCanvas').getContext('2d'),
  winnerOverlay: document.getElementById('winnerOverlay'),
  winnerAvatar: document.getElementById('winnerAvatar'),
  winnerUsername: document.getElementById('winnerUsername'),
  toastContainer: document.getElementById('toastContainer'),
  
  // Form elements
  igUsername: document.getElementById('igUsername'),
  igPassword: document.getElementById('igPassword'),
  loginBtn: document.getElementById('loginBtn'),
  arenaWidth: document.getElementById('arenaWidth'),
  arenaHeight: document.getElementById('arenaHeight'),
  playerSize: document.getElementById('playerSize'),
  spikeCount: document.getElementById('spikeCount'),
  spikeSize: document.getElementById('spikeSize'),
  spikeColor: document.getElementById('spikeColor'),
  gameSpeed: document.getElementById('gameSpeed'),
  fullscreenMode: document.getElementById('fullscreenMode'),
  startBtn: document.getElementById('startBtn'),
  arenaBackground: document.getElementById('arenaBackground')
}};

// Utility functions
function showToast(message, type = 'info', duration = 3000) {{
  const toast = document.createElement('div');
  toast.className = `alert alert-${{type}} alert-dismissible fade show`;
  toast.innerHTML = `
    ${{message}}
    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
  `;
  elements.toastContainer.appendChild(toast);
  
  setTimeout(() => {{
    if (toast.parentNode) {{
      toast.remove();
    }}
  }}, duration);
}}

async function apiCall(path, options = {{}}) {{
  try {{
    const response = await fetch(path, {{
      credentials: 'same-origin',
      ...options
    }});
    
    if (!response.ok) {{
      throw new Error(await response.text());
    }}
    
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {{
      return response.json();
    }}
    return response.text();
  }} catch (error) {{
    throw new Error(`API Error: ${{error.message}}`);
  }}
}}

// Screen recording functions
async function startRecording() {{
  try {{
    // Get canvas stream with high quality
    gameState.recording.stream = elements.canvas.captureStream(60); // 60 FPS
    
    const options = {{
      mimeType: 'video/mp4; codecs=h264',
      videoBitsPerSecond: 8000000 // 8 Mbps for high quality
    }};
    
    // Fallback to webm if mp4 not supported
    if (!MediaRecorder.isTypeSupported(options.mimeType)) {{
      options.mimeType = 'video/webm; codecs=vp9';
    }}
    
    gameState.recording.mediaRecorder = new MediaRecorder(gameState.recording.stream, options);
    gameState.recording.chunks = [];
    
    gameState.recording.mediaRecorder.ondataavailable = (event) => {{
      if (event.data.size > 0) {{
        gameState.recording.chunks.push(event.data);
      }}
    }};
    
    gameState.recording.mediaRecorder.onstop = () => {{
      const blob = new Blob(gameState.recording.chunks, {{
        type: gameState.recording.mediaRecorder.mimeType
      }});
      
      // Create filename with timestamp
      const now = new Date();
      const timestamp = now.toLocaleString('tr-TR', {{
        year: 'numeric',
        month: '2-digit', 
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      }}).replace(/[/:]/g, '-').replace(/[, ]/g, '_');
      
      const extension = gameState.recording.mediaRecorder.mimeType.includes('mp4') ? 'mp4' : 'webm';
      const filename = `Instagram_Follower_Arena_${{timestamp}}.${{extension}}`;
      
      // Create download link
      const url = URL.createObjectURL(blob);
      const downloadLink = document.getElementById('downloadLink');
      downloadLink.href = url;
      downloadLink.download = filename;
      downloadLink.style.display = 'inline-block';
      
      // Hide recording status
      document.getElementById('recordingStatus').style.display = 'none';
      
      showToast('Yüksek kaliteli oyun kaydı hazır! İndirebilirsiniz.', 'success', 5000);
    }};
    
    gameState.recording.mediaRecorder.start(100); // Record in 100ms chunks
    gameState.recording.isRecording = true;
    
    // Show recording status
    document.getElementById('recordingStatus').style.display = 'inline-block';
    
    // Re-render feather icons for the new recording icon
    feather.replace();
    
    console.log('Recording started with', gameState.recording.mediaRecorder.mimeType);
  }} catch (error) {{
    console.error('Recording failed to start:', error);
    showToast('Kayıt başlatılamadı: ' + error.message, 'danger');
  }}
}}

function stopRecording() {{
  if (gameState.recording.isRecording && gameState.recording.mediaRecorder) {{
    gameState.recording.mediaRecorder.stop();
    gameState.recording.isRecording = false;
    
    // Stop all tracks
    if (gameState.recording.stream) {{
      gameState.recording.stream.getTracks().forEach(track => track.stop());
    }}
    
    console.log('Recording stopped');
  }}
}}

// Login functionality
elements.loginBtn.addEventListener('click', async () => {{
  const username = elements.igUsername.value.trim();
  const password = elements.igPassword.value;
  
  if (!username || !password) {{
    showToast('Kullanıcı adı ve şifre gerekli', 'warning');
    return;
  }}
  
  elements.loginBtn.disabled = true;
  elements.loginBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Giriş yapılıyor...';
  
  try {{
    const formData = new URLSearchParams();
    formData.set('username', username);
    formData.set('password', password);
    
    const result = await apiCall('/login', {{
      method: 'POST',
      body: formData
    }});
    
    if (result.ok) {{
      gameState.loggedIn = true;
      elements.startBtn.disabled = false;
      elements.loginPanel.classList.add('hidden');
      showToast('Giriş başarılı! Oyunu başlatabilirsiniz.', 'success');
    }} else {{
      showToast(`Giriş başarısız: ${{result.error || 'Bilinmeyen hata'}}`, 'danger');
    }}
  }} catch (error) {{
    showToast(`Giriş hatası: ${{error.message}}`, 'danger');
  }} finally {{
    elements.loginBtn.disabled = false;
    elements.loginBtn.innerHTML = '<i data-feather="log-in"></i> Giriş Yap';
    feather.replace();
  }}
}});

// Canvas setup
function setupCanvas() {{
  const width = parseInt(elements.arenaWidth.value) || 900;
  const height = parseInt(elements.arenaHeight.value) || 600;
  
  gameState.arena.width = width;
  gameState.arena.height = height;
  gameState.settings.playerDiameter = parseInt(elements.playerSize.value) || 48;
  gameState.settings.spikeCount = parseInt(elements.spikeCount.value) || 4;
  gameState.settings.spikeSize = parseInt(elements.spikeSize.value) || 30;
  gameState.settings.spikeColor = elements.spikeColor.value || '#ff0000';
  gameState.settings.gameSpeed = parseFloat(elements.gameSpeed.value) || 1.0;
  gameState.settings.fullscreen = elements.fullscreenMode.checked;
  
  elements.canvas.width = width;
  elements.canvas.height = height;
  
  // Setup spikes along perimeter
  setupSpikes();
  
  // Apply fullscreen if enabled
  if (gameState.settings.fullscreen) {{
    elements.appContainer.classList.add('fullscreen');
  }}
}}

// Setup spikes that move around the perimeter
function setupSpikes() {{
  const {{ width, height }} = gameState.arena;
  const spikeSize = gameState.settings.spikeSize;
  const spikeCount = gameState.settings.spikeCount;
  
  gameState.spikes = [];
  
  // Calculate perimeter positions
  const perimeter = 2 * (width + height);
  const spacing = perimeter / spikeCount;
  
  for (let i = 0; i < spikeCount; i++) {{
    const progress = (i * spacing + Math.random() * spacing * 0.5) % perimeter;
    const position = getPerimeterPosition(progress, width, height);
    
    gameState.spikes.push({{
      x: position.x,
      y: position.y,
      size: spikeSize,
      progress: progress,
      speed: 20 + Math.random() * 30, // pixels per second along perimeter
      clockwise: Math.random() > 0.5
    }});
  }}
}}

// Get position on perimeter based on progress
function getPerimeterPosition(progress, width, height) {{
  const perimeter = 2 * (width + height);
  const normalizedProgress = progress % perimeter;
  
  if (normalizedProgress <= width) {{
    // Top edge
    return {{ x: normalizedProgress, y: 0 }};
  }} else if (normalizedProgress <= width + height) {{
    // Right edge
    return {{ x: width, y: normalizedProgress - width }};
  }} else if (normalizedProgress <= 2 * width + height) {{
    // Bottom edge
    return {{ x: width - (normalizedProgress - width - height), y: height }};
  }} else {{
    // Left edge
    return {{ x: 0, y: height - (normalizedProgress - 2 * width - height) }};
  }}
}}

// Load players from Instagram followers
async function loadPlayers() {{
  try {{
    const data = await apiCall('/followers?limit=60');
    const followers = data.items || [];
    
    if (followers.length === 0) {{
      throw new Error('Takipçi bulunamadı');
    }}
    
    // Load avatar images
    const avatarPromises = followers.map(async (user) => {{
      return new Promise((resolve, reject) => {{
        const img = new Image();
        img.crossOrigin = 'anonymous';
        img.onload = () => resolve({{ img, user }});
        img.onerror = () => resolve({{ img: null, user }});
        img.src = '/avatar/' + encodeURIComponent(user.avatar_url);
      }});
    }});
    
    const avatars = await Promise.all(avatarPromises);
    
    // Initialize player positions
    gameState.players = avatars.map(({{ img, user }}) => {{
      const positionAngle = Math.random() * Math.PI * 2;
      const distance = Math.min(gameState.arena.width, gameState.arena.height) * 0.2;
      const centerX = gameState.arena.width / 2;
      const centerY = gameState.arena.height / 2;
      
      // Use consistent speed for all players based on game speed setting
      const baseSpeed = 60 * gameState.settings.gameSpeed;
      const velocityAngle = Math.random() * Math.PI * 2;
      const vx = Math.cos(velocityAngle) * baseSpeed;
      const vy = Math.sin(velocityAngle) * baseSpeed;
      
      return {{
        x: centerX + Math.cos(positionAngle) * distance,
        y: centerY + Math.sin(positionAngle) * distance,
        vx: vx,
        vy: vy,
        img: img,
        username: user.username,
        alive: true,
        radius: gameState.settings.playerDiameter / 2
      }};
    }});
    
    showToast(`${{gameState.players.length}} oyuncu yüklendi`, 'success');
  }} catch (error) {{
    throw new Error(`Takipçi yükleme hatası: ${{error.message}}`);
  }}
}}

// Game start
elements.startBtn.addEventListener('click', async () => {{
  if (!gameState.loggedIn) {{
    showToast('Önce Instagram hesabınıza giriş yapın', 'warning');
    return;
  }}
  
  elements.startBtn.disabled = true;
  elements.startBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Yükleniyor...';
  
  try {{
    setupCanvas();
    await loadPlayers();
    
    // Hide settings panel when game starts
    elements.settingsPanel.classList.add('hidden');
    
    gameState.running = true;
    elements.winnerOverlay.classList.remove('show');
    gameState.lastTimestamp = performance.now();
    
    // Start screen recording
    await startRecording();
    
    requestAnimationFrame(gameLoop);
    showToast('Oyun başladı! Kayıt alınıyor...', 'success');
  }} catch (error) {{
    showToast(error.message, 'danger');
    elements.startBtn.disabled = false;
    elements.startBtn.innerHTML = '<i data-feather="play"></i> BAŞLAT';
    feather.replace();
  }}
}});

// Game loop
function gameLoop(timestamp) {{
  if (!gameState.running) return;
  
  const deltaTime = Math.min(0.05, (timestamp - gameState.lastTimestamp) / 1000) * gameState.settings.gameSpeed;
  gameState.lastTimestamp = timestamp;
  
  updateGame(deltaTime);
  renderGame();
  
  // Check win condition
  const alivePlayers = gameState.players.filter(p => p.alive);
  if (alivePlayers.length <= 1) {{
    gameState.running = false;
    
    // Stop recording when game ends
    stopRecording();
    
    if (alivePlayers.length === 1) {{
      showWinner(alivePlayers[0]);
    }}
    return;
  }}
  
  requestAnimationFrame(gameLoop);
}}

// Update game logic
function updateGame(deltaTime) {{
  const {{ width, height }} = gameState.arena;
  
  // Update spike positions
  for (const spike of gameState.spikes) {{
    const direction = spike.clockwise ? 1 : -1;
    spike.progress += spike.speed * deltaTime * direction;
    const perimeter = 2 * (width + height);
    spike.progress = ((spike.progress % perimeter) + perimeter) % perimeter;
    
    const position = getPerimeterPosition(spike.progress, width, height);
    spike.x = position.x;
    spike.y = position.y;
  }}
  
  // Update player positions
  for (const player of gameState.players) {{
    if (!player.alive) continue;
    
    player.x += player.vx * deltaTime;
    player.y += player.vy * deltaTime;
    
    // Boundary collision (rectangular arena)
    const radius = player.radius;
    
    // Left/Right walls
    if (player.x - radius <= 0) {{
      player.x = radius;
      player.vx = Math.abs(player.vx);
    }} else if (player.x + radius >= width) {{
      player.x = width - radius;
      player.vx = -Math.abs(player.vx);
    }}
    
    // Top/Bottom walls
    if (player.y - radius <= 0) {{
      player.y = radius;
      player.vy = Math.abs(player.vy);
    }} else if (player.y + radius >= height) {{
      player.y = height - radius;
      player.vy = -Math.abs(player.vy);
    }}
  }}
  
  // Player collisions
  for (let i = 0; i < gameState.players.length; i++) {{
    const playerA = gameState.players[i];
    if (!playerA.alive) continue;
    
    for (let j = i + 1; j < gameState.players.length; j++) {{
      const playerB = gameState.players[j];
      if (!playerB.alive) continue;
      
      const dx = playerB.x - playerA.x;
      const dy = playerB.y - playerA.y;
      const distance = Math.sqrt(dx * dx + dy * dy);
      const minDistance = playerA.radius + playerB.radius;
      
      if (distance < minDistance && distance > 0) {{
        // Collision response
        const nx = dx / distance;
        const ny = dy / distance;
        
        // Separate players
        const overlap = minDistance - distance;
        const separateX = nx * overlap * 0.5;
        const separateY = ny * overlap * 0.5;
        
        playerA.x -= separateX;
        playerA.y -= separateY;
        playerB.x += separateX;
        playerB.y += separateY;
        
        // Elastic collision
        const relativeVx = playerB.vx - playerA.vx;
        const relativeVy = playerB.vy - playerA.vy;
        const impulse = (relativeVx * nx + relativeVy * ny);
        
        playerA.vx += impulse * nx;
        playerA.vy += impulse * ny;
        playerB.vx -= impulse * nx;
        playerB.vy -= impulse * ny;
      }}
    }}
  }}
  
  // Check spike collisions
  for (const player of gameState.players) {{
    if (!player.alive) continue;
    
    for (const spike of gameState.spikes) {{
      const dx = player.x - spike.x;
      const dy = player.y - spike.y;
      const distance = Math.sqrt(dx * dx + dy * dy);
      
      // Check collision with spike (player radius + spike collision area)
      if (distance < player.radius + spike.size * 0.5) {{
        player.alive = false;
        console.log(`Player ${{player.username}} hit spike at distance ${{distance}}`);
        break;
      }}
    }}
  }}
}}

// Render game
function renderGame() {{
  const ctx = elements.ctx;
  const {{ width, height }} = gameState.arena;
  
  // Clear canvas
  ctx.clearRect(0, 0, width, height);
  
  // Draw arena background
  if (gameState.arenaBackground && gameState.arenaBackground.complete) {{
    // Save context for proper image rendering
    ctx.save();
    
    // Draw background image with proper scaling
    const bgAspectRatio = gameState.arenaBackground.width / gameState.arenaBackground.height;
    const arenaAspectRatio = width / height;
    
    let drawWidth, drawHeight, drawX, drawY;
    
    if (bgAspectRatio > arenaAspectRatio) {{
      // Image is wider, fit by height
      drawHeight = height;
      drawWidth = height * bgAspectRatio;
      drawX = (width - drawWidth) / 2;
      drawY = 0;
    }} else {{
      // Image is taller, fit by width
      drawWidth = width;
      drawHeight = width / bgAspectRatio;
      drawX = 0;
      drawY = (height - drawHeight) / 2;
    }}
    
    ctx.drawImage(gameState.arenaBackground, drawX, drawY, drawWidth, drawHeight);
    
    // Add slight overlay for better visibility
    ctx.fillStyle = 'rgba(0, 0, 0, 0.3)';
    ctx.fillRect(0, 0, width, height);
    
    ctx.restore();
  }} else {{
    // Default black background
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, width, height);
  }}
  
  // Draw arena border
  ctx.strokeStyle = '#22304a';
  ctx.lineWidth = 4;
  ctx.strokeRect(2, 2, width - 4, height - 4);
  
  // Draw spikes
  for (const spike of gameState.spikes) {{
    // Calculate rotation to point toward arena center
    const centerX = width / 2;
    const centerY = height / 2;
    const angle = Math.atan2(centerY - spike.y, centerX - spike.x) + Math.PI / 2;
    drawSpike(ctx, spike.x, spike.y, spike.size, angle, gameState.settings.spikeColor);
  }}
  
  // Draw players
  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  ctx.font = '12px ui-sans-serif, system-ui';
  
  for (const player of gameState.players) {{
    if (!player.alive) continue;
    
    // Draw avatar
    if (player.img && player.img.complete && player.img.naturalWidth > 0) {{
      ctx.save();
      ctx.beginPath();
      ctx.arc(player.x, player.y, player.radius, 0, Math.PI * 2);
      ctx.closePath();
      ctx.clip();
      
      ctx.drawImage(
        player.img,
        player.x - player.radius,
        player.y - player.radius,
        player.radius * 2,
        player.radius * 2
      );
      ctx.restore();
    }} else {{
      // Draw fallback avatar (colored circle with initial)
      ctx.beginPath();
      ctx.arc(player.x, player.y, player.radius, 0, Math.PI * 2);
      ctx.fillStyle = `hsl(${{(player.username.charCodeAt(0) * 137) % 360}}, 50%, 50%)`;
      ctx.fill();
      
      // Draw username initial
      ctx.save();
      ctx.fillStyle = 'white';
      ctx.font = `${{player.radius}}px Arial`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(player.username.charAt(0).toUpperCase(), player.x, player.y);
      ctx.restore();
    }}
    
    // Draw border
    ctx.beginPath();
    ctx.arc(player.x, player.y, player.radius, 0, Math.PI * 2);
    ctx.strokeStyle = 'var(--player-border)';
    ctx.lineWidth = 2;
    ctx.stroke();
    
    // Draw username below player
    ctx.fillStyle = '#ffffff';
    ctx.font = '11px ui-sans-serif, system-ui';
    ctx.strokeStyle = '#000000';
    ctx.lineWidth = 2;
    ctx.strokeText(`@${{player.username}}`, player.x, player.y + player.radius + 16);
    ctx.fillText(`@${{player.username}}`, player.x, player.y + player.radius + 16);
  }}
}}

// Show winner
function showWinner(winner) {{
  if (winner.img) {{
    elements.winnerAvatar.src = winner.img.src;
  }}
  elements.winnerUsername.textContent = `@${{winner.username}}`;
  elements.winnerOverlay.classList.add('show');
  
  // Launch fireworks
  launchFireworks();
}}

// Fireworks effect
function launchFireworks() {{
  const canvas = elements.canvas;
  const ctx = elements.ctx;
  const particles = [];
  
  // Create firework particles
  for (let i = 0; i < 100; i++) {{
    const angle = (Math.PI * 2 * i) / 100;
    const speed = 80 + Math.random() * 80;
    particles.push({{
      x: canvas.width / 2,
      y: canvas.height / 2,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      life: 1.0,
      color: `hsl(${{Math.random() * 360}}, 100%, 60%)`
    }});
  }}
  
  let animationFrames = 0;
  const maxFrames = 120;
  
  function animateFireworks() {{
    // Don't clear the canvas, draw over the game
    renderGame();
    
    ctx.save();
    for (const particle of particles) {{
      if (particle.life <= 0) continue;
      
      particle.x += particle.vx * 0.016;
      particle.y += particle.vy * 0.016;
      particle.vy += 200 * 0.016; // gravity
      particle.life -= 0.008;
      
      ctx.globalAlpha = Math.max(0, particle.life);
      ctx.fillStyle = particle.color;
      ctx.beginPath();
      ctx.arc(particle.x, particle.y, 3, 0, Math.PI * 2);
      ctx.fill();
    }}
    ctx.restore();
    
    animationFrames++;
    if (animationFrames < maxFrames) {{
      requestAnimationFrame(animateFireworks);
    }}
  }}
  
  requestAnimationFrame(animateFireworks);
}}

// Fullscreen toggle
elements.fullscreenMode.addEventListener('change', () => {{
  if (elements.fullscreenMode.checked) {{
    if (document.documentElement.requestFullscreen) {{
      document.documentElement.requestFullscreen();
    }}
  }} else {{
    if (document.exitFullscreen) {{
      document.exitFullscreen();
    }}
    elements.appContainer.classList.remove('fullscreen');
  }}
}});

// Handle fullscreen events
document.addEventListener('fullscreenchange', () => {{
  if (document.fullscreenElement) {{
    elements.appContainer.classList.add('fullscreen');
  }} else {{
    elements.appContainer.classList.remove('fullscreen');
    elements.fullscreenMode.checked = false;
  }}
}});

// Handle window resize
window.addEventListener('resize', () => {{
  if (gameState.running) {{
    // Maintain canvas size
    const canvas = elements.canvas;
    const container = elements.gameContainer;
    const containerRect = container.getBoundingClientRect();
    
    // Scale canvas to fit container while maintaining aspect ratio
    const scaleX = containerRect.width / gameState.arena.width;
    const scaleY = containerRect.height / gameState.arena.height;
    const scale = Math.min(scaleX, scaleY, 1);
    
    canvas.style.width = `${{gameState.arena.width * scale}}px`;
    canvas.style.height = `${{gameState.arena.height * scale}}px`;
  }}
}});

// Restart game functionality
document.getElementById('restartBtn').addEventListener('click', () => {{
  gameState.running = false;
  
  // Stop any active recording
  stopRecording();
  
  elements.winnerOverlay.classList.remove('show');
  elements.startBtn.disabled = false;
  elements.startBtn.innerHTML = '<i data-feather="play"></i> BAŞLAT';
  
  // Hide recording UI elements
  document.getElementById('recordingStatus').style.display = 'none';
  document.getElementById('downloadLink').style.display = 'none';
  
  // Reset game state
  gameState.players = [];
  gameState.spikes = [];
  
  // Clear canvas
  elements.ctx.clearRect(0, 0, gameState.arena.width, gameState.arena.height);
  
  // Start new game automatically
  elements.startBtn.click();
  
  feather.replace();
}});

// Back to settings functionality  
document.getElementById('backToSettingsBtn').addEventListener('click', () => {{
  gameState.running = false;
  
  // Stop any active recording
  stopRecording();
  
  elements.winnerOverlay.classList.remove('show');
  elements.settingsPanel.classList.remove('hidden');
  elements.startBtn.disabled = false;
  elements.startBtn.innerHTML = '<i data-feather="play"></i> BAŞLAT';
  
  // Hide recording UI elements
  document.getElementById('recordingStatus').style.display = 'none';
  document.getElementById('downloadLink').style.display = 'none';
  
  // Reset fullscreen if active
  if (elements.fullscreenMode.checked) {{
    elements.fullscreenMode.checked = false;
    if (document.exitFullscreen) {{
      document.exitFullscreen();
    }}
    elements.appContainer.classList.remove('fullscreen');
  }}
  
  // Reset game state
  gameState.players = [];
  gameState.spikes = [];
  
  // Clear canvas
  elements.ctx.clearRect(0, 0, gameState.arena.width, gameState.arena.height);
  
  feather.replace();
}});

// Spike drawing function
function drawSpike(ctx, x, y, size, rotation, color = '#ff0000') {{
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rotation);
  
  // Draw spike as straight triangle pointing inward
  ctx.beginPath();
  ctx.moveTo(0, -size); // Sharp tip
  ctx.lineTo(-size * 0.2, size * 0.3); // Bottom left
  ctx.lineTo(size * 0.2, size * 0.3); // Bottom right
  ctx.closePath();
  
  // Create gradient with selected color
  const gradient = ctx.createLinearGradient(0, -size, 0, size * 0.3);
  // Lighten color for tip
  const lightColor = lightenColor(color, 0.3);
  gradient.addColorStop(0, lightColor);
  gradient.addColorStop(1, color);
  ctx.fillStyle = gradient;
  ctx.fill();
  
  // Add black outline
  ctx.strokeStyle = '#000000';
  ctx.lineWidth = 2;
  ctx.stroke();
  
  // Add highlight on the tip
  ctx.beginPath();
  ctx.moveTo(0, -size);
  ctx.lineTo(-size * 0.1, -size * 0.7);
  ctx.strokeStyle = lightenColor(color, 0.5);
  ctx.lineWidth = 1;
  ctx.stroke();
  
  ctx.restore();
}}

// Helper function to lighten color
function lightenColor(color, amount) {{
  const num = parseInt(color.replace('#', ''), 16);
  const r = Math.min(255, (num >> 16) + Math.round(255 * amount));
  const g = Math.min(255, ((num >> 8) & 0x00FF) + Math.round(255 * amount));
  const b = Math.min(255, (num & 0x0000FF) + Math.round(255 * amount));
  return `#${{((r << 16) | (g << 8) | b).toString(16).padStart(6, '0')}}`;
}}

// Background image handling
elements.arenaBackground.addEventListener('change', (event) => {{
  const file = event.target.files[0];
  if (file) {{
    const reader = new FileReader();
    reader.onload = (e) => {{
      const img = new Image();
      img.onload = () => {{
        gameState.arenaBackground = img;
        showToast('Arena arka planı yüklendi!', 'success');
      }};
      img.src = e.target.result;
    }};
    reader.readAsDataURL(file);
  }}
}});

// Initialize
feather.replace();
</script>
</body>
</html>
"""
    return make_response(html)


@app.post("/login")
def login():
    global IG
    if Client is None:
        return jsonify({"ok": False, "error": "instagrapi yüklü değil"}), 500
    
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    
    if not username or not password:
        return jsonify({"ok": False, "error": "Kullanıcı adı ve şifre gerekli"})
    
    try:
        IG = Client()
        IG.login(username, password)
        save_session()
        return jsonify({"ok": True})
    except Exception as e:
        if "LoginRequired" in str(type(e)) or "login" in str(e).lower():
            return jsonify({"ok": False, "error": f"Giriş gerekli: {str(e)}"})
        return jsonify({"ok": False, "error": f"Giriş hatası: {str(e)}"})


@app.get("/followers")
def get_followers():
    global IG
    if IG is None:
        return jsonify({"error": "Önce giriş yapın"}), 401
    
    try:
        limit = int(request.args.get("limit", 50))
        user_id = str(IG.user_id)
        followers = IG.user_followers(user_id, amount=limit)
        
        # Convert to serializable format
        followers_data = []
        for user_id, user_info in list(followers.items())[:limit]:
            try:
                followers_data.append({
                    "user_id": str(user_id),
                    "username": str(user_info.username) if hasattr(user_info, 'username') else str(user_id),
                    "full_name": str(user_info.full_name) if hasattr(user_info, 'full_name') else "",
                    "avatar_url": str(user_info.profile_pic_url) if hasattr(user_info, 'profile_pic_url') else "",
                    "is_private": bool(user_info.is_private) if hasattr(user_info, 'is_private') else False,
                    "is_verified": bool(getattr(user_info, 'is_verified', False))
                })
            except Exception as e:
                # Skip problematic users
                continue
        
        return jsonify({
            "items": followers_data,
            "count": len(followers_data)
        })
    
    except Exception as e:
        return jsonify({"error": f"Takipçi verisi alınamadı: {str(e)}"}), 500


@app.get("/avatar/<path:url>")
@lru_cache(maxsize=100)
def proxy_avatar(url):
    """Proxy avatar images to avoid CORS issues"""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        # Create response with proper headers
        img_response = make_response(response.content)
        img_response.headers['Content-Type'] = response.headers.get('Content-Type', 'image/jpeg')
        img_response.headers['Cache-Control'] = 'public, max-age=3600'
        img_response.headers['Access-Control-Allow-Origin'] = '*'
        
        return img_response
    except Exception:
        # Return a default avatar on error
        return "", 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
