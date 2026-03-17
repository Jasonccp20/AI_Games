import cv2
import mediapipe as mp
import time
import random
import math
import numpy as np
import os

# --- 音效模組 (嘗試導入 pygame 用於音效) ---
try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    SOUND_ENABLED = True
    print("✓ 音效系統已啟用 (pygame)")
except ImportError:
    SOUND_ENABLED = False
    print("⚠ pygame 未安裝，音效功能將被停用")
    print("  請執行: pip install pygame")

# --- 音效生成器 ---
class SoundGenerator:
    def __init__(self):
        if not SOUND_ENABLED:
            return
        self.sample_rate = 44100
        self.sounds = {}
        self._generate_sounds()
    
    def _generate_sounds(self):
        """生成各種遊戲音效"""
        self.sounds['takeoff'] = self._create_takeoff_sound()
        self.sounds['landing'] = self._create_landing_sound()
        self.sounds['success'] = self._create_success_sound()
        self.sounds['move'] = self._create_move_sound()
        self.sounds['warning'] = self._create_warning_sound()
        self.sounds['gameover'] = self._create_gameover_sound()
        self.sounds['start'] = self._create_start_sound()
    
    def _create_takeoff_sound(self):
        """起飛音效 - 上升的嗡嗡聲"""
        duration = 0.5
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        freq = 200 + 300 * t / duration  # 頻率上升
        sound = np.sin(2 * np.pi * freq * t) * np.exp(-t * 2)
        sound += np.sin(2 * np.pi * freq * 1.5 * t) * 0.3 * np.exp(-t * 2)
        return self._to_pygame_sound(sound * 0.4)
    
    def _create_landing_sound(self):
        """降落音效 - 下降的嗡嗡聲"""
        duration = 0.5
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        freq = 500 - 300 * t / duration  # 頻率下降
        sound = np.sin(2 * np.pi * freq * t) * np.exp(-t * 2)
        return self._to_pygame_sound(sound * 0.4)
    
    def _create_success_sound(self):
        """成功音效"""
        duration = 0.3
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        frequencies = [523, 659, 784]
        segment_len = len(t) // 3
        sound = np.zeros(len(t))
        for i, freq in enumerate(frequencies):
            start = i * segment_len
            end = (i + 1) * segment_len if i < 2 else len(t)
            segment_t = t[start:end] - t[start]
            envelope = np.exp(-segment_t * 8)
            sound[start:end] = np.sin(2 * np.pi * freq * segment_t) * envelope
        return self._to_pygame_sound(sound * 0.5)
    
    def _create_move_sound(self):
        """移動音效"""
        duration = 0.1
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        sound = np.sin(2 * np.pi * 300 * t) * np.exp(-t * 20)
        return self._to_pygame_sound(sound * 0.2)
    
    def _create_warning_sound(self):
        """警告音效"""
        duration = 0.15
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        sound = np.sin(2 * np.pi * 880 * t) * np.exp(-t * 20)
        return self._to_pygame_sound(sound * 0.3)
    
    def _create_gameover_sound(self):
        """遊戲結束音效"""
        duration = 0.8
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        frequencies = [392, 330, 262]
        segment_len = len(t) // 3
        sound = np.zeros(len(t))
        for i, freq in enumerate(frequencies):
            start = i * segment_len
            end = (i + 1) * segment_len if i < 2 else len(t)
            segment_t = t[start:end] - t[start]
            envelope = np.exp(-segment_t * 3)
            sound[start:end] = np.sin(2 * np.pi * freq * segment_t) * envelope
        return self._to_pygame_sound(sound * 0.4)
    
    def _create_start_sound(self):
        """開始音效"""
        duration = 0.6
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        envelope = np.exp(-t * 2)
        sound = np.sin(2 * np.pi * 440 * t) * envelope
        sound += np.sin(2 * np.pi * 554 * t) * envelope * 0.7
        sound += np.sin(2 * np.pi * 659 * t) * envelope * 0.5
        return self._to_pygame_sound(sound * 0.4)
    
    def _to_pygame_sound(self, sound_array):
        """將 numpy 數組轉換為 pygame Sound 對象"""
        sound_array = np.clip(sound_array, -1, 1)
        sound_array = (sound_array * 32767).astype(np.int16)
        stereo = np.column_stack((sound_array, sound_array))
        return pygame.sndarray.make_sound(stereo)
    
    def play(self, sound_name):
        """播放指定音效"""
        if not SOUND_ENABLED:
            return
        if sound_name in self.sounds:
            self.sounds[sound_name].play()


# --- 初始化設定 ---
mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

# 視窗設定
WINDOW_NAME = 'Drone Gesture Control'
WIDTH, HEIGHT = 1280, 720

# 顏色定義 (B, G, R)
COLOR_SKY = (230, 200, 150)  # 淺藍天空
COLOR_GROUND = (100, 180, 100)  # 綠地
COLOR_TEXT = (255, 255, 255)
COLOR_SUCCESS = (0, 255, 0)
COLOR_WARNING = (0, 165, 255)
COLOR_DANGER = (0, 0, 255)
COLOR_TARGET = (0, 255, 255)
COLOR_PLAYER_ZONE = (0, 255, 255)

# 無人機設定
DRONE_SIZE = 80
DRONE_SPEED = 8

# 玩家站位區域設定
PLAYER_ZONE_X = WIDTH // 2
PLAYER_ZONE_Y = HEIGHT // 2 + 50
PLAYER_ZONE_WIDTH = 400
PLAYER_ZONE_HEIGHT = 500


class Drone:
    """無人機類別"""
    def __init__(self, image_path=None):
        self.x = WIDTH // 2
        self.y = HEIGHT - 100  # 地面位置
        self.target_x = self.x
        self.target_y = self.y
        self.ground_y = HEIGHT - 100
        self.is_flying = False
        self.is_landing = False
        self.propeller_angle = 0
        self.size = DRONE_SIZE
        
        # 載入無人機圖片
        self.image = None
        if image_path and os.path.exists(image_path):
            self.image = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
            if self.image is not None:
                # 調整大小
                self.image = cv2.resize(self.image, (self.size * 2, self.size * 2))
                print(f"✓ 成功載入無人機圖片: {image_path}")
            else:
                print(f"⚠ 無法讀取圖片: {image_path}")
        else:
            print(f"⚠ 找不到無人機圖片，將使用程式繪製")
    
    def takeoff(self):
        """起飛"""
        if not self.is_flying:
            self.is_flying = True
            self.is_landing = False
            self.target_y = HEIGHT // 2
            return True
        return False
    
    def land(self):
        """降落"""
        if self.is_flying:
            self.is_landing = True
            self.target_y = self.ground_y
            return True
        return False
    
    def move_to(self, x, y):
        """移動到指定位置"""
        if self.is_flying and not self.is_landing:
            # 限制移動範圍
            self.target_x = max(self.size, min(WIDTH - self.size, x))
            self.target_y = max(100, min(HEIGHT - 150, y))
    
    def update(self):
        """更新無人機位置"""
        # 平滑移動
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        
        if abs(dx) > 2:
            self.x += dx * 0.1
        if abs(dy) > 2:
            self.y += dy * 0.1
        
        # 檢查是否降落完成
        if self.is_landing and abs(self.y - self.ground_y) < 5:
            self.is_flying = False
            self.is_landing = False
            self.y = self.ground_y
        
        # 更新螺旋槳角度
        if self.is_flying:
            self.propeller_angle += 30
    
    def draw(self, image):
        """繪製無人機"""
        x, y = int(self.x), int(self.y)
        
        if self.image is not None:
            # 使用載入的圖片
            self._draw_with_image(image, x, y)
        else:
            # 程式繪製無人機
            self._draw_programmatic(image, x, y)
    
    def _draw_with_image(self, image, x, y):
        """使用圖片繪製無人機"""
        h, w = self.image.shape[:2]
        x1 = x - w // 2
        y1 = y - h // 2
        x2 = x1 + w
        y2 = y1 + h
        
        # 確保不超出邊界
        if x1 < 0:
            x1 = 0
        if y1 < 0:
            y1 = 0
        if x2 > WIDTH:
            x2 = WIDTH
        if y2 > HEIGHT:
            y2 = HEIGHT
        
        # 計算圖片的裁剪區域
        img_x1 = max(0, -int(x - w // 2))
        img_y1 = max(0, -int(y - h // 2))
        img_x2 = w - max(0, x2 - WIDTH)
        img_y2 = h - max(0, y2 - HEIGHT)
        
        if img_x2 > img_x1 and img_y2 > img_y1 and x2 > x1 and y2 > y1:
            roi = image[y1:y2, x1:x2]
            drone_crop = self.image[img_y1:img_y2, img_x1:img_x2]
            
            if drone_crop.shape[2] == 4:  # 有 alpha 通道
                alpha = drone_crop[:, :, 3] / 255.0
                for c in range(3):
                    roi[:, :, c] = (1 - alpha) * roi[:, :, c] + alpha * drone_crop[:, :, c]
            else:
                roi[:] = drone_crop[:, :, :3]
        
        # 如果在飛行中，繪製螺旋槳動畫效果
        if self.is_flying:
            self._draw_propeller_effect(image, x, y - h // 4)
    
    def _draw_programmatic(self, image, x, y):
        """程式繪製無人機"""
        # 機身
        body_color = (50, 50, 50)
        cv2.ellipse(image, (x, y), (40, 20), 0, 0, 360, body_color, -1)
        cv2.ellipse(image, (x, y), (40, 20), 0, 0, 360, (100, 100, 100), 2)
        
        # 機臂
        arm_positions = [(-50, -30), (50, -30), (-50, 30), (50, 30)]
        for ax, ay in arm_positions:
            cv2.line(image, (x, y), (x + ax, y + ay), (80, 80, 80), 4)
            
            # 馬達
            cv2.circle(image, (x + ax, y + ay), 12, (60, 60, 60), -1)
            
            # 螺旋槳
            if self.is_flying:
                angle = self.propeller_angle + (ax + ay) * 2
                for i in range(2):
                    rad = math.radians(angle + i * 180)
                    px = int((x + ax) + 20 * math.cos(rad))
                    py = int((y + ay) + 20 * math.sin(rad))
                    cv2.line(image, (x + ax, y + ay), (px, py), (200, 200, 200), 3)
            else:
                # 靜止的螺旋槳
                cv2.line(image, (x + ax - 15, y + ay), (x + ax + 15, y + ay), (150, 150, 150), 2)
        
        # 攝影機
        cv2.circle(image, (x, y + 5), 8, (0, 0, 150), -1)
        cv2.circle(image, (x, y + 5), 4, (0, 0, 255), -1)
        
        # LED 燈
        led_color = (0, 255, 0) if self.is_flying else (0, 0, 255)
        cv2.circle(image, (x - 35, y), 5, led_color, -1)
        cv2.circle(image, (x + 35, y), 5, led_color, -1)
    
    def _draw_propeller_effect(self, image, x, y):
        """繪製螺旋槳模糊效果"""
        overlay = image.copy()
        # 繪製半透明的圓形表示旋轉
        for i in range(4):
            angle = self.propeller_angle + i * 90
            offset_x = int(50 * math.cos(math.radians(angle * 0.5)))
            offset_y = int(30 * math.sin(math.radians(angle * 0.5)))
            cv2.circle(overlay, (x + offset_x, y + offset_y), 25, (200, 200, 200), 1)
        cv2.addWeighted(overlay, 0.3, image, 0.7, 0, image)


class Target:
    """目標區域類別"""
    def __init__(self):
        self.x = 0
        self.y = 0
        self.radius = 50
        self.active = False
        self.pulse = 0
    
    def spawn(self):
        """生成新目標"""
        self.x = random.randint(150, WIDTH - 150)
        self.y = random.randint(150, HEIGHT - 250)
        self.active = True
        self.pulse = 0
    
    def update(self):
        """更新動畫"""
        self.pulse = (self.pulse + 5) % 360
    
    def check_reached(self, drone_x, drone_y):
        """檢查無人機是否到達目標"""
        if not self.active:
            return False
        dist = math.sqrt((self.x - drone_x)**2 + (self.y - drone_y)**2)
        return dist < self.radius + 30
    
    def draw(self, image):
        """繪製目標"""
        if not self.active:
            return
        
        # 脈衝效果
        pulse_size = int(10 * math.sin(math.radians(self.pulse)))
        
        # 外圈
        cv2.circle(image, (self.x, self.y), self.radius + pulse_size, COLOR_TARGET, 3)
        
        # 內圈
        cv2.circle(image, (self.x, self.y), self.radius // 2, COLOR_TARGET, 2)
        
        # 中心點
        cv2.circle(image, (self.x, self.y), 5, COLOR_TARGET, -1)
        
        # 十字準心
        cv2.line(image, (self.x - 30, self.y), (self.x + 30, self.y), COLOR_TARGET, 2)
        cv2.line(image, (self.x, self.y - 30), (self.x, self.y + 30), COLOR_TARGET, 2)
        
        # 標籤
        cv2.putText(image, "TARGET", (self.x - 35, self.y - self.radius - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_TARGET, 2)


class LandingPad:
    """降落區域類別"""
    def __init__(self):
        self.x = WIDTH // 2
        self.y = HEIGHT - 100
        self.width = 120
        self.height = 40
        self.active = False
    
    def spawn(self, x=None):
        """生成降落區"""
        if x is None:
            self.x = random.randint(150, WIDTH - 150)
        else:
            self.x = x
        self.active = True
    
    def check_landed(self, drone_x, drone_y, drone_flying):
        """檢查是否成功降落"""
        if not self.active or drone_flying:
            return False
        return (abs(drone_x - self.x) < self.width // 2 and 
                abs(drone_y - self.y) < 30)
    
    def draw(self, image):
        """繪製降落區"""
        if not self.active:
            return
        
        # 降落平台
        x1 = self.x - self.width // 2
        y1 = self.y - self.height // 2
        x2 = self.x + self.width // 2
        y2 = self.y + self.height // 2
        
        # 平台底色
        cv2.rectangle(image, (x1, y1), (x2, y2), (80, 80, 80), -1)
        cv2.rectangle(image, (x1, y1), (x2, y2), (150, 150, 150), 2)
        
        # H 標記
        cv2.putText(image, "H", (self.x - 15, self.y + 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
        
        # 角落標記
        corner_size = 15
        cv2.line(image, (x1, y1), (x1 + corner_size, y1), COLOR_SUCCESS, 3)
        cv2.line(image, (x1, y1), (x1, y1 + corner_size), COLOR_SUCCESS, 3)
        cv2.line(image, (x2, y1), (x2 - corner_size, y1), COLOR_SUCCESS, 3)
        cv2.line(image, (x2, y1), (x2, y1 + corner_size), COLOR_SUCCESS, 3)
        cv2.line(image, (x1, y2), (x1 + corner_size, y2), COLOR_SUCCESS, 3)
        cv2.line(image, (x1, y2), (x1, y2 - corner_size), COLOR_SUCCESS, 3)
        cv2.line(image, (x2, y2), (x2 - corner_size, y2), COLOR_SUCCESS, 3)
        cv2.line(image, (x2, y2), (x2, y2 - corner_size), COLOR_SUCCESS, 3)


def recognize_gesture(hand_landmarks):
    """
    識別手勢
    返回: 'open' (張開手掌), 'fist' (握拳), 'point_up' (指向上), 'point_down' (指向下), 'none'
    """
    if not hand_landmarks:
        return 'none', None
    
    landmarks = hand_landmarks.landmark
    
    # 獲取關鍵點
    wrist = landmarks[mp_hands.HandLandmark.WRIST]
    thumb_tip = landmarks[mp_hands.HandLandmark.THUMB_TIP]
    index_tip = landmarks[mp_hands.HandLandmark.INDEX_FINGER_TIP]
    index_mcp = landmarks[mp_hands.HandLandmark.INDEX_FINGER_MCP]
    middle_tip = landmarks[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
    middle_mcp = landmarks[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
    ring_tip = landmarks[mp_hands.HandLandmark.RING_FINGER_TIP]
    ring_mcp = landmarks[mp_hands.HandLandmark.RING_FINGER_MCP]
    pinky_tip = landmarks[mp_hands.HandLandmark.PINKY_TIP]
    pinky_mcp = landmarks[mp_hands.HandLandmark.PINKY_MCP]
    
    # 計算手掌中心（用於移動控制）
    palm_x = (wrist.x + index_mcp.x + pinky_mcp.x) / 3
    palm_y = (wrist.y + index_mcp.y + pinky_mcp.y) / 3
    palm_center = (palm_x, palm_y)
    
    # 檢查手指是否伸展
    def is_finger_extended(tip, mcp):
        return tip.y < mcp.y - 0.05
    
    index_extended = is_finger_extended(index_tip, index_mcp)
    middle_extended = is_finger_extended(middle_tip, middle_mcp)
    ring_extended = is_finger_extended(ring_tip, ring_mcp)
    pinky_extended = is_finger_extended(pinky_tip, pinky_mcp)
    
    fingers_extended = sum([index_extended, middle_extended, ring_extended, pinky_extended])
    
    # 張開手掌 (4-5 根手指伸展) - 起飛
    if fingers_extended >= 3:
        return 'open', palm_center
    
    # 握拳 (0-1 根手指伸展) - 降落
    if fingers_extended <= 1 and not index_extended:
        return 'fist', palm_center
    
    # 食指指向 - 移動控制
    if index_extended and not middle_extended and not ring_extended and not pinky_extended:
        return 'point', (index_tip.x, index_tip.y)
    
    return 'other', palm_center


def draw_gesture_guide(image, gesture, drone_state):
    """繪製手勢指南"""
    guide_x = 50
    guide_y = 500
    
    # 背景
    cv2.rectangle(image, (guide_x - 10, guide_y - 30), (guide_x + 280, guide_y + 120), (0, 0, 0), -1)
    cv2.rectangle(image, (guide_x - 10, guide_y - 30), (guide_x + 280, guide_y + 120), (100, 100, 100), 2)
    
    cv2.putText(image, "Gesture Guide:", (guide_x, guide_y), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    # 根據無人機狀態顯示可用手勢
    if not drone_state['flying']:
        cv2.putText(image, "[Open Palm] = Takeoff", (guide_x, guide_y + 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_SUCCESS, 1)
    else:
        cv2.putText(image, "[Point] = Move", (guide_x, guide_y + 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_TARGET, 1)
        cv2.putText(image, "[Fist] = Land", (guide_x, guide_y + 55), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_WARNING, 1)
    
    # 當前手勢
    gesture_names = {
        'open': 'Open Palm',
        'fist': 'Fist',
        'point': 'Pointing',
        'other': 'Other',
        'none': 'No Hand'
    }
    cv2.putText(image, f"Current: {gesture_names.get(gesture, 'Unknown')}", (guide_x, guide_y + 90), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)


def draw_player_zone(image, hand_detected, show_guide=True):
    """繪製玩家站位區域"""
    x1 = PLAYER_ZONE_X - PLAYER_ZONE_WIDTH // 2
    y1 = PLAYER_ZONE_Y - PLAYER_ZONE_HEIGHT // 2
    x2 = PLAYER_ZONE_X + PLAYER_ZONE_WIDTH // 2
    y2 = PLAYER_ZONE_Y + PLAYER_ZONE_HEIGHT // 2
    
    zone_color = COLOR_SUCCESS if hand_detected else COLOR_PLAYER_ZONE
    
    # 虛線框
    dash_length = 20
    gap_length = 10
    
    for x in range(x1, x2, dash_length + gap_length):
        end_x = min(x + dash_length, x2)
        cv2.line(image, (x, y1), (end_x, y1), zone_color, 2)
        cv2.line(image, (x, y2), (end_x, y2), zone_color, 2)
    
    for y in range(y1, y2, dash_length + gap_length):
        end_y = min(y + dash_length, y2)
        cv2.line(image, (x1, y), (x1, end_y), zone_color, 2)
        cv2.line(image, (x2, y), (x2, end_y), zone_color, 2)
    
    # 角落標記
    corner_size = 25
    corners = [(x1, y1), (x2, y1), (x1, y2), (x2, y2)]
    for cx, cy in corners:
        dx = corner_size if cx == x1 else -corner_size
        dy = corner_size if cy == y1 else -corner_size
        cv2.line(image, (cx, cy), (cx + dx, cy), zone_color, 4)
        cv2.line(image, (cx, cy), (cx, cy + dy), zone_color, 4)
    
    if show_guide:
        guide_text = "Hand Detected!" if hand_detected else "Show Your Hand Here"
        font = cv2.FONT_HERSHEY_SIMPLEX
        text_size = cv2.getTextSize(guide_text, font, 0.7, 2)[0]
        text_x = PLAYER_ZONE_X - text_size[0] // 2
        text_y = y1 - 15
        cv2.rectangle(image, (text_x - 5, text_y - 20), (text_x + text_size[0] + 5, text_y + 5), (0, 0, 0), -1)
        cv2.putText(image, guide_text, (text_x, text_y), font, 0.7, zone_color, 2)


def draw_background(image):
    """繪製背景"""
    # 天空漸層
    for y in range(HEIGHT - 150):
        ratio = y / (HEIGHT - 150)
        color = (
            int(230 - 50 * ratio),  # B
            int(200 - 30 * ratio),  # G
            int(150 + 50 * ratio)   # R
        )
        cv2.line(image, (0, y), (WIDTH, y), color, 1)
    
    # 地面
    cv2.rectangle(image, (0, HEIGHT - 150), (WIDTH, HEIGHT), COLOR_GROUND, -1)
    
    # 草地紋理
    for i in range(50):
        x = random.randint(0, WIDTH)
        y = random.randint(HEIGHT - 140, HEIGHT - 10)
        cv2.line(image, (x, y), (x + random.randint(-5, 5), y - random.randint(5, 15)), 
                 (80, 150, 80), 1)


def draw_text_centered(image, text, font_scale, color, y_pos, thickness=2):
    """在畫面中央繪製文字"""
    font = cv2.FONT_HERSHEY_SIMPLEX
    text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
    text_x = (WIDTH - text_size[0]) // 2
    cv2.putText(image, text, (text_x, y_pos), font, font_scale, color, thickness, cv2.LINE_AA)


def main():
    cap = cv2.VideoCapture(0)
    cap.set(3, WIDTH)
    cap.set(4, HEIGHT)

    # 初始化音效系統
    sound_gen = SoundGenerator() if SOUND_ENABLED else None

    # 載入無人機圖片
    script_dir = os.path.dirname(os.path.abspath(__file__))
    drone_image_path = os.path.join(script_dir, "drone.png")
    
    # 遊戲物件
    drone = Drone(drone_image_path)
    target = Target()
    landing_pad = LandingPad()

    # 遊戲變數
    state = "MENU"
    score = 0
    missions_completed = 0
    game_duration = 60.0
    start_time = 0
    
    # 任務變數
    current_mission = "TAKEOFF"  # TAKEOFF, FLY_TO_TARGET, LAND
    mission_start_time = 0
    
    # 手勢控制變數
    last_gesture = 'none'
    gesture_hold_time = 0
    GESTURE_THRESHOLD = 0.3  # 需要維持手勢的時間（秒）

    with mp_hands.Hands(
        model_complexity=0,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5,
        max_num_hands=1
    ) as hands:
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # 鏡像並轉色
            frame = cv2.flip(frame, 1)
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image_rgb.flags.writeable = False
            results = hands.process(image_rgb)
            image_rgb.flags.writeable = True
            
            # 創建遊戲畫面（半透明疊加攝影機畫面）
            game_image = frame.copy()
            
            # 繪製半透明背景
            overlay = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            draw_background(overlay)
            cv2.addWeighted(overlay, 0.3, game_image, 0.7, 0, game_image)

            # 識別手勢
            gesture = 'none'
            gesture_pos = None
            hand_detected = False
            
            if results.multi_hand_landmarks:
                hand_detected = True
                hand_landmarks = results.multi_hand_landmarks[0]
                gesture, gesture_pos = recognize_gesture(hand_landmarks)
                
                # 繪製手部骨架
                mp_drawing.draw_landmarks(
                    game_image, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                    mp_drawing.DrawingSpec(color=(255, 255, 0), thickness=2, circle_radius=2)
                )

            # --- 狀態機邏輯 ---

            if state == "MENU":
                # 繪製玩家區域
                draw_player_zone(game_image, hand_detected)
                
                # 繪製靜止的無人機
                drone.draw(game_image)
                
                # 選單畫面
                overlay = game_image.copy()
                cv2.rectangle(overlay, (150, 150), (WIDTH - 150, 550), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.8, game_image, 0.2, 0, game_image)
                
                draw_text_centered(game_image, "DRONE GESTURE CONTROL", 2, (0, 255, 255), 250, 4)
                draw_text_centered(game_image, "Control the drone with your hand!", 1, (255, 255, 255), 320, 2)
                
                draw_text_centered(game_image, "Open Palm = Takeoff", 0.8, COLOR_SUCCESS, 380, 2)
                draw_text_centered(game_image, "Point Finger = Move", 0.8, COLOR_TARGET, 420, 2)
                draw_text_centered(game_image, "Fist = Land", 0.8, COLOR_WARNING, 460, 2)
                
                draw_text_centered(game_image, "Press 'A' to Start", 1, (200, 200, 200), 520, 2)
                
                key = cv2.waitKey(10) & 0xFF
                if key == ord('a') or key == ord('A'):
                    state = "PLAYING"
                    score = 0
                    missions_completed = 0
                    start_time = time.time()
                    current_mission = "TAKEOFF"
                    drone.x = WIDTH // 2
                    drone.y = drone.ground_y
                    drone.is_flying = False
                    target.active = False
                    landing_pad.active = False
                    
                    if sound_gen:
                        sound_gen.play('start')

            elif state == "PLAYING":
                elapsed_time = time.time() - start_time
                remaining_time = max(0, game_duration - elapsed_time)
                
                if remaining_time <= 0:
                    state = "GAMEOVER"
                    if sound_gen:
                        sound_gen.play('gameover')
                    continue

                # 繪製玩家區域
                draw_player_zone(game_image, hand_detected)
                
                # 更新和繪製目標/降落區
                target.update()
                target.draw(game_image)
                landing_pad.draw(game_image)
                
                # 手勢控制邏輯
                if gesture == last_gesture and gesture != 'none':
                    gesture_hold_time += 1/30  # 假設 30 FPS
                else:
                    gesture_hold_time = 0
                last_gesture = gesture
                
                # 處理手勢
                if gesture_hold_time > GESTURE_THRESHOLD:
                    if gesture == 'open' and not drone.is_flying:
                        if drone.takeoff():
                            if sound_gen:
                                sound_gen.play('takeoff')
                    
                    elif gesture == 'fist' and drone.is_flying and not drone.is_landing:
                        if drone.land():
                            if sound_gen:
                                sound_gen.play('landing')
                
                # 指向控制移動
                if gesture == 'point' and gesture_pos and drone.is_flying and not drone.is_landing:
                    target_x = int(gesture_pos[0] * WIDTH)
                    target_y = int(gesture_pos[1] * HEIGHT)
                    drone.move_to(target_x, target_y)
                
                # 更新無人機
                drone.update()
                drone.draw(game_image)
                
                # 任務邏輯
                if current_mission == "TAKEOFF":
                    # 顯示任務提示
                    cv2.rectangle(game_image, (WIDTH//2 - 200, 120), (WIDTH//2 + 200, 180), (0, 0, 0), -1)
                    draw_text_centered(game_image, "Mission: TAKEOFF!", 1, COLOR_SUCCESS, 160, 2)
                    draw_text_centered(game_image, "Open your palm to takeoff", 0.6, (200, 200, 200), 175, 1)
                    
                    if drone.is_flying:
                        score += 10
                        missions_completed += 1
                        current_mission = "FLY_TO_TARGET"
                        target.spawn()
                        if sound_gen:
                            sound_gen.play('success')
                
                elif current_mission == "FLY_TO_TARGET":
                    cv2.rectangle(game_image, (WIDTH//2 - 200, 120), (WIDTH//2 + 200, 180), (0, 0, 0), -1)
                    draw_text_centered(game_image, "Mission: FLY TO TARGET!", 1, COLOR_TARGET, 160, 2)
                    draw_text_centered(game_image, "Point to move the drone", 0.6, (200, 200, 200), 175, 1)
                    
                    if target.check_reached(drone.x, drone.y):
                        score += 20
                        missions_completed += 1
                        target.active = False
                        current_mission = "LAND"
                        landing_pad.spawn()
                        if sound_gen:
                            sound_gen.play('success')
                
                elif current_mission == "LAND":
                    cv2.rectangle(game_image, (WIDTH//2 - 200, 120), (WIDTH//2 + 200, 180), (0, 0, 0), -1)
                    draw_text_centered(game_image, "Mission: LAND!", 1, COLOR_WARNING, 160, 2)
                    draw_text_centered(game_image, "Make a fist to land on the pad", 0.6, (200, 200, 200), 175, 1)
                    
                    if landing_pad.check_landed(drone.x, drone.y, drone.is_flying):
                        score += 30
                        missions_completed += 1
                        landing_pad.active = False
                        current_mission = "TAKEOFF"
                        if sound_gen:
                            sound_gen.play('success')
                
                # UI - 時間和分數
                cv2.rectangle(game_image, (50, 30), (WIDTH - 50, 80), (50, 50, 50), -1)
                bar_width = int((remaining_time / game_duration) * (WIDTH - 110))
                bar_color = (0, 200, 0) if remaining_time > 10 else (0, 0, 255)
                cv2.rectangle(game_image, (55, 35), (55 + bar_width, 75), bar_color, -1)
                cv2.putText(game_image, f"Time: {int(remaining_time)}s", (70, 65), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                cv2.putText(game_image, f"Score: {score}", (WIDTH - 200, 65), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                
                # 手勢指南
                draw_gesture_guide(game_image, gesture, {'flying': drone.is_flying})
                
                # 無人機狀態
                status = "Flying" if drone.is_flying else ("Landing..." if drone.is_landing else "Grounded")
                cv2.putText(game_image, f"Drone: {status}", (WIDTH - 200, 110), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            elif state == "GAMEOVER":
                # 繪製最終畫面
                drone.draw(game_image)
                
                overlay = game_image.copy()
                cv2.rectangle(overlay, (0, 0), (WIDTH, HEIGHT), (0, 0, 50), -1)
                cv2.addWeighted(overlay, 0.7, game_image, 0.3, 0, game_image)
                
                draw_text_centered(game_image, "MISSION COMPLETE!", 2, (255, 255, 255), 200, 4)
                draw_text_centered(game_image, f"Final Score: {score}", 1.5, COLOR_SUCCESS, 300, 3)
                draw_text_centered(game_image, f"Missions Completed: {missions_completed}", 1, (200, 200, 200), 380, 2)
                
                # 評價
                if score >= 200:
                    rating = "EXPERT PILOT!"
                elif score >= 150:
                    rating = "SKILLED OPERATOR!"
                elif score >= 100:
                    rating = "GOOD FLYING!"
                else:
                    rating = "KEEP PRACTICING!"
                
                draw_text_centered(game_image, rating, 1.2, COLOR_TARGET, 450, 2)
                draw_text_centered(game_image, "Press 'A' to Play Again", 0.8, (200, 200, 200), 530, 2)
                draw_text_centered(game_image, "Press 'Q' to Quit", 0.6, (150, 150, 150), 580, 1)
                
                key = cv2.waitKey(10) & 0xFF
                if key == ord('a') or key == ord('A'):
                    state = "PLAYING"
                    score = 0
                    missions_completed = 0
                    start_time = time.time()
                    current_mission = "TAKEOFF"
                    drone = Drone(drone_image_path)
                    target = Target()
                    landing_pad = LandingPad()
                    
                    if sound_gen:
                        sound_gen.play('start')

            # 顯示畫面
            cv2.imshow(WINDOW_NAME, game_image)

            # 按 Q 退出
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()
    if SOUND_ENABLED:
        pygame.mixer.quit()


if __name__ == "__main__":
    main()