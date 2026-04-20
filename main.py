import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
from PIL import Image
import math
import random
import time
from datetime import datetime 
import json 

# --- 1. DATA CONFIGURATION & STATUS ---
EARTH_RADIUS = 2.0

with open('data.json', 'r') as f:
    CITIES = json.load(f)

STARS = []
for _ in range(400):
    s_lat = random.uniform(-90, 90)
    s_lon = random.uniform(-180, 180)
    s_lat_rad, s_lon_rad = math.radians(s_lat), math.radians(s_lon)
    sx = 40 * math.cos(s_lat_rad) * math.sin(s_lon_rad)
    sy = 40 * math.sin(s_lat_rad)
    sz = 40 * math.cos(s_lat_rad) * math.cos(s_lon_rad)
    STARS.append((sx, sy, sz))

# --- FEATURE 1: SATELLITE DATA INIT ---
SATELLITES = []
for i in range(3):
    SATELLITES.append({
        'orbit_radius': 2.8 + (i * 0.5),
        'speed': 0.01 + (i * 0.005),
        'angle': random.uniform(0, 360),
        'axis': [(1,0,0), (0,1,0), (0,0,1)][i]
    })
# --------------------------------------

# Terminal Logs
TERMINAL_LOGS = ["[SYSTEM] Initializing GeoPulse Network...", "[SYSTEM] Establishing secure connections..."]

def add_log(message):
    """Adds a new message to the terminal log"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    TERMINAL_LOGS.append(f"[{timestamp}] {message}")
    if len(TERMINAL_LOGS) > 6: # Keep only the last 6 logs
        TERMINAL_LOGS.pop(0)

# --- 2. MATH & LOGIC ---
def lat_lon_to_3d(lat, lon, radius):
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    x = radius * math.cos(lat_rad) * math.sin(lon_rad)
    y = radius * math.sin(lat_rad)
    z = radius * math.cos(lat_rad) * math.cos(lon_rad)
    return (x, y, z)

def draw_stars():
    glPointSize(1.5)
    glBegin(GL_POINTS)
    for sx, sy, sz in STARS:
        intensity = random.uniform(0.3, 1.0)
        glColor3f(intensity, intensity, intensity)
        glVertex3f(sx, sy, sz)
    glEnd()
    glPointSize(1.0)

# --- FEATURE 1: DRAW SATELLITES FUNCTION ---
def draw_satellites():
    glPointSize(5.0)
    for sat in SATELLITES:
        sat['angle'] += sat['speed']
        x = sat['orbit_radius'] * math.cos(sat['angle'])
        y = sat['orbit_radius'] * math.sin(sat['angle'])
        
        glPushMatrix()
        if sat['axis'] == (1,0,0): glRotatef(sat['angle']*20, 1, 0, 0)
        elif sat['axis'] == (0,1,0): glRotatef(sat['angle']*20, 0, 1, 0)
        
        glBegin(GL_POINTS)
        glColor3f(1.0, 1.0, 0.5) # Yellowish satellite color
        glVertex3f(x, y, 0)
        glEnd()
        glPopMatrix()
    glPointSize(1.0)
# -------------------------------------------

def draw_atmosphere(radius):
    glPushMatrix()
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_FALSE)
    glColor4f(0.2, 0.5, 1.0, 0.15) 
    quad = gluNewQuadric()
    gluSphere(quad, radius * 1.03, 50, 50)
    glDepthMask(GL_TRUE)
    glDisable(GL_BLEND)
    glPopMatrix()

def draw_arc(p1, p2, arc_height=2.5, is_warning=False):
    glLineWidth(1.5)
    glBegin(GL_LINE_STRIP)
    if is_warning: glColor3f(1.0, 0.5, 0.0) 
    else: glColor3f(0.0, 0.8, 1.0) 
    
    segments = 30
    for i in range(segments + 1):
        t = i / float(segments)
        lx = p1[0]*(1-t) + p2[0]*t
        ly = p1[1]*(1-t) + p2[1]*t
        lz = p1[2]*(1-t) + p2[2]*t
        mag = math.sqrt(lx**2 + ly**2 + lz**2)
        scale = EARTH_RADIUS + (arc_height - EARTH_RADIUS) * (1 - (2*t - 1)**2)
        glVertex3f((lx/mag)*scale, (ly/mag)*scale, (lz/mag)*scale)
    glEnd()

def draw_pulse_on_arc(p1, p2, t, arc_height=2.5):
    lx = p1[0]*(1-t) + p2[0]*t
    ly = p1[1]*(1-t) + p2[1]*t
    lz = p1[2]*(1-t) + p2[2]*t
    mag = math.sqrt(lx**2 + ly**2 + lz**2)
    current_scale = EARTH_RADIUS + (arc_height - EARTH_RADIUS) * (1 - (2*t - 1)**2)
    
    glPointSize(8.0)
    glBegin(GL_POINTS)
    glColor3f(1.0, 1.0, 1.0)
    glVertex3f((lx/mag)*current_scale, (ly/mag)*current_scale, (lz/mag)*current_scale)
    glEnd()

def draw_data_bar(pos, height, status, is_hovered):
    glLineWidth(5.0 if is_hovered else 2.0) 
    glBegin(GL_LINES)
    glVertex3f(pos[0], pos[1], pos[2])
    
    if status == "Online": color = (0.0, 1.0, 0.0)
    elif status == "Warning": color = (1.0, 1.0, 0.0)
    else: color = (1.0, 0.0, 0.0)
    
    if is_hovered: color = (1.0, 1.0, 1.0) 
    
    glColor3f(*color)
    mag = math.sqrt(pos[0]**2 + pos[1]**2 + pos[2]**2)
    end_scale = (mag + height) / mag
    glVertex3f(pos[0]*end_scale, pos[1]*end_scale, pos[2]*end_scale)
    glEnd()
    glLineWidth(1.0)

# --- 3. 2D HUD & TEXT LOGIC ---
def draw_text(x, y, text, font, color=(0, 255, 255, 255)):
    text_surface = font.render(text, True, color)
    text_data = pygame.image.tostring(text_surface, "RGBA", True)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glWindowPos2d(x, y)
    glDrawPixels(text_surface.get_width(), text_surface.get_height(), GL_RGBA, GL_UNSIGNED_BYTE, text_data)
    glDisable(GL_BLEND)

def render_node_panel(display_width, display_height, font, city, data):
    start_y = 150
    draw_text(display_width - 320, display_height - start_y, f"--- NODE DETAILS ---", font, (200, 200, 255, 255))
    draw_text(display_width - 320, display_height - (start_y + 30), f"City: {city}", font)
    
    color = (0, 255, 0, 255) if data['status'] == 'Online' else (255, 255, 0, 255) if data['status'] == 'Warning' else (255, 0, 0, 255)
    draw_text(display_width - 320, display_height - (start_y + 60), f"Status: {data['status']}", font, color)
    
    traffic = f"{int((data['current_val']/1.0)*100)}%" if data['status'] != 'Offline' else "0%"
    draw_text(display_width - 320, display_height - (start_y + 90), f"Traffic Load: {traffic}", font)
    draw_text(display_width - 320, display_height - (start_y + 120), f"Lat: {data['lat']} | Lon: {data['lon']}", font, (150, 150, 150, 255))

def render_terminal(display_height, font):
    """Renders the live terminal logs on the bottom left"""
    start_y = 160
    draw_text(20, start_y + 25, "LIVE EVENT TERMINAL:", font, (200, 200, 200, 255))
    for i, log in enumerate(TERMINAL_LOGS):
        color = (0, 255, 0, 255) # Default Green
        if "WARNING" in log: color = (255, 255, 0, 255) # Yellow
        elif "ERROR" in log or "OFFLINE" in log: color = (255, 50, 50, 255) # Red
        elif "SYSTEM" in log: color = (0, 200, 255, 255) # Cyan
        
        draw_text(20, start_y - (i * 20), log, font, color)

# --- 4. SETUP & MAIN ---
def load_texture(filename):
    try:
        img = Image.open(filename)
        img_data = img.convert("RGBA").tobytes()
        tex_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height, 0, GL_RGBA, GL_UNSIGNED_BYTE, img_data)
        return tex_id
    except: return None

def setup_lighting():
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glLightfv(GL_LIGHT0, GL_POSITION, [5.0, 5.0, 5.0, 1.0])
    glLightfv(GL_LIGHT0, GL_AMBIENT, [0.2, 0.2, 0.2, 1.0])
    glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.8, 0.8, 0.8, 1.0])

def main():
    pygame.init()
    
    # --- মিউজিক সেটআপ ---
    pygame.mixer.init()
    try:
        pygame.mixer.music.load("assets/bg_ambient.mp3") 
        pygame.mixer.music.set_volume(0.3)  
        pygame.mixer.music.play(-1)         
        add_log("[SYSTEM] Audio Engine: assets/bg_ambient.mp3 loaded.")
    except Exception as e:
        add_log(f"[ERROR] Audio Load Failed: {e}")
    # -----------------------------------
    
    display = (1400, 900)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("GeoPulse Pro: Command Center")

    hud_font = pygame.font.SysFont('Consolas', 20, bold=True)
    terminal_font = pygame.font.SysFont('Consolas', 14, bold=False)
    city_font = pygame.font.SysFont('Arial', 18, bold=True)

    gluPerspective(45, (display[0] / display[1]), 0.1, 100.0)
    glTranslatef(0.0, 0.0, -9.0) 

    glEnable(GL_DEPTH_TEST)
    earth_tex = load_texture("assets/earth.jpg")
    quadric = gluNewQuadric()
    gluQuadricTexture(quadric, GL_TRUE)
    gluQuadricNormals(quadric, GLU_SMOOTH) 

    city_coords = {}
    for city, data in CITIES.items():
        city_coords[city] = lat_lon_to_3d(data['lat'], data['lon'], EARTH_RADIUS)
        data['current_val'] = data['val']

    # Camera Rotation Variables
    rot_x, rot_y = 0, 0
    target_rot_x, target_rot_y = 0, 0 
    
    mouse_down = False
    last_mouse_pos = (0, 0)
    
    hovered_city = None
    selected_city = None

    clock = pygame.time.Clock()
    
    hotkeys = {
        K_1: "Dhaka", K_2: "New York", K_3: "London", K_4: "Tokyo",
        K_5: "Sydney", K_6: "Dubai", K_7: "Paris", K_8: "Singapore",
        K_9: "Cape Town", K_0: "Rio de Janeiro",
        K_b: "Berlin", K_m: "Mumbai", K_s: "Seoul" 
    }
    
    while True:
        pulse_time = (pygame.time.get_ticks() / 1000.0) % 3.0 / 3.0
        mouse_x, mouse_y = pygame.mouse.get_pos()

        # Random Log Generator & Traffic Simulation
        for city, data in CITIES.items():
            if data['status'] != "Offline":
                noise = random.uniform(-0.01, 0.01)
                data['current_val'] = max(0.1, min(1.0, data['current_val'] + noise))
                
                if random.random() < 0.001:
                    if data['status'] == "Warning":
                        add_log(f"WARNING: High packet loss detected at {city} node.")
                    else:
                        add_log(f"INFO: Traffic spike normalized in {city}.")

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); return
            
            if event.type == pygame.KEYDOWN:
                if event.key in hotkeys:
                    target_city = hotkeys[event.key]
                    target_rot_x = CITIES[target_city]['lat']
                    target_rot_y = -CITIES[target_city]['lon']
                    selected_city = target_city
                    add_log(f"SYSTEM: Auto-focusing camera to {target_city}...")
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: 
                    if hovered_city: 
                        selected_city = hovered_city 
                        add_log(f"USER: Accessed details for {selected_city}.")
                    else:
                        selected_city = None 
                        mouse_down = True
                        last_mouse_pos = pygame.mouse.get_pos()
                        target_rot_x, target_rot_y = rot_x, rot_y 
                elif event.button == 4: glTranslatef(0.0, 0.0, 0.5)
                elif event.button == 5: glTranslatef(0.0, 0.0, -0.5)
                    
            if event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1: mouse_down = False
                    
            if event.type == pygame.MOUSEMOTION and mouse_down:
                x, y = pygame.mouse.get_pos()
                rot_y += (x - last_mouse_pos[0]) * 0.5
                rot_x += (y - last_mouse_pos[1]) * 0.5
                target_rot_x, target_rot_y = rot_x, rot_y 
                last_mouse_pos = (x, y)

        rot_x += (target_rot_x - rot_x) * 0.05
        diff_y = (target_rot_y - rot_y) % 360
        if diff_y > 180: diff_y -= 360
        rot_y += diff_y * 0.05

        glClearColor(0.0, 0.0, 0.0, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        glPushMatrix()
        glRotatef(rot_y * 0.1, 0, 1, 0) 
        draw_stars()
        glPopMatrix()

        glPushMatrix()
        glRotatef(rot_x, 1, 0, 0)
        glRotatef(rot_y, 0, 1, 0)

        # --- FEATURE 1: DRAW SATELLITES ---
        draw_satellites()
        # ----------------------------------

        modelview = glGetDoublev(GL_MODELVIEW_MATRIX)
        projection = glGetDoublev(GL_PROJECTION_MATRIX)
        viewport = glGetIntegerv(GL_VIEWPORT)

        scale_x = viewport[2] / display[0]
        scale_y = viewport[3] / display[1]
        
        ogl_mouse_x = mouse_x * scale_x
        ogl_mouse_y = (display[1] - mouse_y) * scale_y

        setup_lighting()
        glEnable(GL_TEXTURE_2D)
        glColor3f(1.0, 1.0, 1.0) 
        if earth_tex: glBindTexture(GL_TEXTURE_2D, earth_tex)
        
        glPushMatrix()
        glRotatef(-90, 1, 0, 0) 
        glRotatef(-180, 0, 0, 1)
        gluSphere(quadric, EARTH_RADIUS, 50, 50)
        glPopMatrix()

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING) 

        draw_atmosphere(EARTH_RADIUS)

        hovered_city = None
        for city, pos in city_coords.items():
            try:
                win_x, win_y, win_z = gluProject(pos[0], pos[1], pos[2], modelview, projection, viewport)
                
                is_hovered = False
                distance = math.hypot(win_x - ogl_mouse_x, win_y - ogl_mouse_y)
                
                if win_z < 1.0 and distance < 35:
                    hovered_city = city
                    is_hovered = True
                
                draw_data_bar(pos, CITIES[city]['current_val'], CITIES[city]['status'], is_hovered)
                
                if win_z < 1.0:
                    text_col = (255, 255, 255, 255) if is_hovered else (200, 255, 200, 200)
                    draw_text(int(win_x/scale_x) + 10, int(win_y/scale_y) + 10, city, city_font, text_col)
            except: pass
        
        connections = [
            ("Dhaka", "New York"), ("Dhaka", "London"), ("Dhaka", "Tokyo"), 
            ("Sydney", "Tokyo"), ("Dubai", "London"), ("Paris", "New York"), 
            ("Singapore", "Dhaka"), ("Rio de Janeiro", "Cape Town"), 
            ("Berlin", "London"), ("Mumbai", "Dubai"), ("Seoul", "Tokyo"),
            ("Moscow", "Berlin"), ("Toronto", "New York"), ("Mumbai", "Singapore"),
            ("Berlin", "Paris"), ("Seoul", "Sydney")
        ]
        
        for start_city, end_city in connections:
            stat1, stat2 = CITIES[start_city]['status'], CITIES[end_city]['status']
            if stat1 != "Offline" and stat2 != "Offline":
                p1, p2 = city_coords[start_city], city_coords[end_city]
                is_warning = (stat1 == "Warning" or stat2 == "Warning")
                
                draw_arc(p1, p2, is_warning=is_warning)
                speed = 2.0 if is_warning else 1.0
                fast_pulse = (pygame.time.get_ticks() * speed / 1000.0) % 3.0 / 3.0
                draw_pulse_on_arc(p1, p2, fast_pulse) 

        glPopMatrix()

        # Render UI Elements
        draw_text(20, display[1] - 40, "GeoPulse Pro: Command Center", hud_font, (255, 255, 0, 255))
        draw_text(20, display[1] - 70, f"System Status: MONITORING", hud_font, (0, 255, 255, 255))
        draw_text(20, display[1] - 100, "Shortcuts: Keys 1-0 to Auto-Focus", hud_font, (150, 150, 150, 255))
        
        # --- FEATURE 2: GLOBAL CLOCK ---
        current_time = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        draw_text(display[0] - 320, display[1] - 40, f"TIME: {current_time}", hud_font, (0, 255, 0, 255))
        # -------------------------------

        render_terminal(display[1], terminal_font)
        
        # --- FEATURE 3: DYNAMIC NODE PANEL ---
        # মাউস যার ওপর থাকবে, অথবা যেটাতে ক্লিক করা হয়েছে, তার ডিটেইলস দেখাবে
        active_city = hovered_city if hovered_city else selected_city
        if active_city:
            render_node_panel(display[0], display[1], hud_font, active_city, CITIES[active_city])
        # -------------------------------------

        pygame.display.flip()
        clock.tick(60)

if __name__ == "__main__":
    main()
    
    