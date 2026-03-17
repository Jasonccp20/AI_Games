import cv2
import mediapipe as mp
import time
import random
import math
import numpy as np
import threading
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

# --- 音效生成器 (使用 numpy 生成簡單音效) ---
class SoundGenerator:
    def __init__(self):
        if not SOUND_ENABLED:
            return
        self.sample_rate = 44100
        self.sounds = {}
        self._generate_sounds()
        
        # 背景音樂相關
        self.bgm_playing = False
        self.bgm_path = None
        self._find_bgm_file()
    
    def _find_bgm_file(self):
        """尋找背景音樂檔案"""
        # 取得當前腳本所在目錄
        script_dir = os.path.dirname(os.path.abspath(__file__))
        bgm_filename = "BabySharkDance.mp3"
        bgm_path = os.path.join(script_dir, bgm_filename)
        
        if os.path.exists(bgm_path):
            self.bgm_path = bgm_path
            print(f"✓ 找到背景音樂: {bgm_path}")
        else:
            print(f"⚠ 找不到背景音樂檔案: {bgm_path}")
            print(f"  請將 {bgm_filename} 放在與程式相同的資料夾中")
            self.bgm_path = None
    
    def _generate_sounds(self):
        """生成各種遊戲音效"""
        # 得分音效 - 上升的歡樂音階
        self.sounds['score'] = self._create_score_sound()
        # 遊戲開始音效
        self.sounds['start'] = self._create_start_sound()
        # 遊戲結束音效
        self.sounds['gameover'] = self._create_gameover_sound()
        # 倒數警告音效
        self.sounds['warning'] = self._create_warning_sound()
        # 任務切換音效
        self.sounds['task_change'] = self._create_task_change_sound()
    
    def _create_score_sound(self):
        """創建得分音效 - 快樂的上升音階"""
        duration = 0.25
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        # 三個連續上升的音符 C5, E5, G5
        frequencies = [523, 659, 784]
        segment_len = len(t) // 3
        sound = np.zeros(len(t))
        
        for i, freq in enumerate(frequencies):
            start = i * segment_len
            end = (i + 1) * segment_len if i < 2 else len(t)
            segment_t = t[start:end] - t[start]
            envelope = np.exp(-segment_t * 8)  # 快速衰減
            sound[start:end] = np.sin(2 * np.pi * freq * segment_t) * envelope
        
        # 加入一些和聲
        harmonics = np.sin(2 * np.pi * 1046 * t) * 0.3 * np.exp(-t * 6)
        sound = sound + harmonics
        
        return self._to_pygame_sound(sound * 0.5)
    
    def _create_start_sound(self):
        """創建遊戲開始音效 - 興奮的上升滑音"""
        duration = 0.6
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        envelope = np.exp(-t * 2)
        sound = np.sin(2 * np.pi * 440 * t) * envelope
        sound += np.sin(2 * np.pi * 554 * t) * envelope * 0.7
        sound += np.sin(2 * np.pi * 659 * t) * envelope * 0.5
        
        return self._to_pygame_sound(sound * 0.4)
    
    def _create_gameover_sound(self):
        """創建遊戲結束音效 - 下降的音階"""
        duration = 0.8
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        # 下降音階 G4, E4, C4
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
    
    def _create_warning_sound(self):
        """創建倒數警告音效"""
        duration = 0.15
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        freq = 880  # A5
        envelope = np.exp(-t * 20)
        sound = np.sin(2 * np.pi * freq * t) * envelope
        
        return self._to_pygame_sound(sound * 0.3)
    
    def _create_task_change_sound(self):
        """創建任務切換音效"""
        duration = 0.15
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        freq = 600
        envelope = np.exp(-t * 15)
        sound = np.sin(2 * np.pi * freq * t) * envelope
        sound += np.sin(2 * np.pi * freq * 1.5 * t) * envelope * 0.5
        
        return self._to_pygame_sound(sound * 0.3)
    
    def _to_pygame_sound(self, sound_array):
        """將 numpy 數組轉換為 pygame Sound 對象"""
        # 正規化並轉換為 16-bit 整數
        sound_array = np.clip(sound_array, -1, 1)
        sound_array = (sound_array * 32767).astype(np.int16)
        
        # 創建立體聲
        stereo = np.column_stack((sound_array, sound_array))
        
        return pygame.sndarray.make_sound(stereo)
    
    def play(self, sound_name):
        """播放指定音效"""
        if not SOUND_ENABLED:
            return
        if sound_name in self.sounds:
            self.sounds[sound_name].play()
    
    def start_bgm(self):
        """開始播放背景音樂（循環）"""
        if not SOUND_ENABLED:
            return
        
        if self.bgm_path and os.path.exists(self.bgm_path):
            try:
                pygame.mixer.music.load(self.bgm_path)
                pygame.mixer.music.set_volume(0.5)  # 設定音量為 50%
                pygame.mixer.music.play(-1)  # -1 表示無限循環
                self.bgm_playing = True
                print("♪ 背景音樂開始播放")
            except Exception as e:
                print(f"⚠ 播放背景音樂時發生錯誤: {e}")
                self.bgm_playing = False
        else:
            print("⚠ 無法播放背景音樂（檔案不存在）")
            self.bgm_playing = False
    
    def stop_bgm(self):
        """停止背景音樂"""
        if SOUND_ENABLED:
            pygame.mixer.music.stop()
        self.bgm_playing = False
    
    def pause_bgm(self):
        """暫停背景音樂"""
        if SOUND_ENABLED:
            pygame.mixer.music.pause()
    
    def unpause_bgm(self):
        """繼續播放背景音樂"""
        if SOUND_ENABLED:
            pygame.mixer.music.unpause()


# --- 初始化設定 ---
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose

# 視窗設定
WINDOW_NAME = 'Baby Shark AI Dance'
WIDTH, HEIGHT = 1280, 720

# 玩家站位區域設定
PLAYER_ZONE_X = WIDTH // 2
PLAYER_ZONE_Y = HEIGHT // 2 + 50
PLAYER_ZONE_WIDTH = 400
PLAYER_ZONE_HEIGHT = 500

# 顏色定義 (B, G, R)
COLOR_BG = (255, 255, 255)
COLOR_TEXT = (0, 0, 0)
COLOR_SUCCESS = (0, 255, 0)
COLOR_WAIT = (0, 165, 255)  # Orange
COLOR_BAR = (255, 0, 0)
COLOR_PLAYER_ZONE = (0, 255, 255)  # 黃色 (玩家區域)
COLOR_PLAYER_ZONE_OK = (0, 255, 0)  # 綠色 (玩家在正確位置)
COLOR_PLAYER_ZONE_WARNING = (0, 0, 255)  # 紅色 (玩家不在正確位置)

# --- 輔助函數 ---

def calculate_distance(p1, p2):
    """計算兩點之間的歐幾里得距離"""
    return math.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

def draw_text_centered(image, text, font_scale, color, y_pos, thickness=2):
    """在畫面中央繪製文字"""
    font = cv2.FONT_HERSHEY_SIMPLEX
    text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
    text_x = (WIDTH - text_size[0]) // 2
    cv2.putText(image, text, (text_x, y_pos), font, font_scale, color, thickness, cv2.LINE_AA)

def draw_music_indicator(image, is_playing, has_file):
    """繪製音樂播放指示器"""
    # 在右上角顯示音樂圖示
    x, y = WIDTH - 100, 140
    
    if not has_file:
        color = (100, 100, 100)  # 灰色 - 沒有音樂檔案
    elif is_playing:
        color = (0, 255, 0)  # 綠色 - 正在播放
    else:
        color = (0, 165, 255)  # 橘色 - 有檔案但未播放
    
    # 繪製簡單的音符符號
    cv2.circle(image, (x, y), 8, color, -1)
    cv2.line(image, (x + 8, y), (x + 8, y - 25), color, 3)
    cv2.ellipse(image, (x + 15, y - 25), (8, 5), 0, 0, 360, color, -1)
    
    # 如果正在播放，添加音波效果
    if is_playing:
        for i in range(3):
            cv2.ellipse(image, (x + 35, y - 10), (8 + i*6, 12 + i*6), 0, -60, 60, color, 2)

def draw_player_zone(image, landmarks=None, show_guide=True):
    """
    繪製玩家站位區域
    landmarks: 如果提供，會檢測玩家是否在正確位置
    show_guide: 是否顯示引導文字
    """
    # 計算區域邊界
    x1 = PLAYER_ZONE_X - PLAYER_ZONE_WIDTH // 2
    y1 = PLAYER_ZONE_Y - PLAYER_ZONE_HEIGHT // 2
    x2 = PLAYER_ZONE_X + PLAYER_ZONE_WIDTH // 2
    y2 = PLAYER_ZONE_Y + PLAYER_ZONE_HEIGHT // 2
    
    player_in_zone = False
    
    # 如果有偵測到玩家骨架，檢查是否在區域內
    if landmarks:
        # 使用鼻子和肩膀的中點來判斷玩家位置
        nose = landmarks[mp_pose.PoseLandmark.NOSE.value]
        left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
        right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        
        # 計算身體中心點（像素座標）
        center_x = int(((left_shoulder.x + right_shoulder.x) / 2) * WIDTH)
        center_y = int(nose.y * HEIGHT)
        
        # 檢查是否在區域內
        if x1 < center_x < x2 and y1 < center_y < y2:
            player_in_zone = True
    
    # 選擇顏色
    if landmarks is None:
        zone_color = COLOR_PLAYER_ZONE  # 黃色 - 等待偵測
    elif player_in_zone:
        zone_color = COLOR_PLAYER_ZONE_OK  # 綠色 - 位置正確
    else:
        zone_color = COLOR_PLAYER_ZONE_WARNING  # 紅色 - 位置不正確
    
    # 繪製外框（虛線效果）
    dash_length = 20
    gap_length = 10
    
    # 上邊
    for x in range(x1, x2, dash_length + gap_length):
        end_x = min(x + dash_length, x2)
        cv2.line(image, (x, y1), (end_x, y1), zone_color, 3)
    
    # 下邊
    for x in range(x1, x2, dash_length + gap_length):
        end_x = min(x + dash_length, x2)
        cv2.line(image, (x, y2), (end_x, y2), zone_color, 3)
    
    # 左邊
    for y in range(y1, y2, dash_length + gap_length):
        end_y = min(y + dash_length, y2)
        cv2.line(image, (x1, y), (x1, end_y), zone_color, 3)
    
    # 右邊
    for y in range(y1, y2, dash_length + gap_length):
        end_y = min(y + dash_length, y2)
        cv2.line(image, (x2, y), (x2, end_y), zone_color, 3)
    
    # 繪製四個角落的標記
    corner_size = 30
    corner_thickness = 5
    
    # 左上角
    cv2.line(image, (x1, y1), (x1 + corner_size, y1), zone_color, corner_thickness)
    cv2.line(image, (x1, y1), (x1, y1 + corner_size), zone_color, corner_thickness)
    
    # 右上角
    cv2.line(image, (x2, y1), (x2 - corner_size, y1), zone_color, corner_thickness)
    cv2.line(image, (x2, y1), (x2, y1 + corner_size), zone_color, corner_thickness)
    
    # 左下角
    cv2.line(image, (x1, y2), (x1 + corner_size, y2), zone_color, corner_thickness)
    cv2.line(image, (x1, y2), (x1, y2 - corner_size), zone_color, corner_thickness)
    
    # 右下角
    cv2.line(image, (x2, y2), (x2 - corner_size, y2), zone_color, corner_thickness)
    cv2.line(image, (x2, y2), (x2, y2 - corner_size), zone_color, corner_thickness)
    
    # 繪製中心十字準心
    cross_size = 20
    cv2.line(image, (PLAYER_ZONE_X - cross_size, PLAYER_ZONE_Y), 
             (PLAYER_ZONE_X + cross_size, PLAYER_ZONE_Y), zone_color, 2)
    cv2.line(image, (PLAYER_ZONE_X, PLAYER_ZONE_Y - cross_size), 
             (PLAYER_ZONE_X, PLAYER_ZONE_Y + cross_size), zone_color, 2)
    
    # 顯示引導文字
    if show_guide:
        if landmarks is None:
            guide_text = "Stand Here"
            guide_color = COLOR_PLAYER_ZONE
        elif player_in_zone:
            guide_text = "Perfect Position!"
            guide_color = COLOR_PLAYER_ZONE_OK
        else:
            guide_text = "Move to the Zone!"
            guide_color = COLOR_PLAYER_ZONE_WARNING
        
        # 在區域上方顯示文字
        font = cv2.FONT_HERSHEY_SIMPLEX
        text_size = cv2.getTextSize(guide_text, font, 0.8, 2)[0]
        text_x = PLAYER_ZONE_X - text_size[0] // 2
        text_y = y1 - 15
        
        # 文字背景
        cv2.rectangle(image, (text_x - 10, text_y - 25), 
                      (text_x + text_size[0] + 10, text_y + 10), (0, 0, 0), -1)
        cv2.putText(image, guide_text, (text_x, text_y), font, 0.8, guide_color, 2, cv2.LINE_AA)
    
    # 繪製人形輪廓提示（半透明）
    if landmarks is None or not player_in_zone:
        draw_silhouette(image, PLAYER_ZONE_X, PLAYER_ZONE_Y, zone_color)
    
    return player_in_zone

def draw_silhouette(image, center_x, center_y, color):
    """繪製人形輪廓提示"""
    # 半透明效果
    overlay = image.copy()
    alpha = 0.3
    
    # 頭部
    head_y = center_y - 150
    cv2.circle(overlay, (center_x, head_y), 40, color, 2)
    
    # 身體
    body_top = head_y + 50
    body_bottom = center_y + 80
    cv2.line(overlay, (center_x, body_top), (center_x, body_bottom), color, 2)
    
    # 肩膀
    shoulder_y = body_top + 20
    cv2.line(overlay, (center_x - 60, shoulder_y), (center_x + 60, shoulder_y), color, 2)
    
    # 手臂
    cv2.line(overlay, (center_x - 60, shoulder_y), (center_x - 100, shoulder_y + 80), color, 2)
    cv2.line(overlay, (center_x + 60, shoulder_y), (center_x + 100, shoulder_y + 80), color, 2)
    
    # 腿部
    cv2.line(overlay, (center_x, body_bottom), (center_x - 50, body_bottom + 120), color, 2)
    cv2.line(overlay, (center_x, body_bottom), (center_x + 50, body_bottom + 120), color, 2)
    
    # 混合
    cv2.addWeighted(overlay, alpha, image, 1 - alpha, 0, image)

# --- 動作識別邏輯 ---

def check_pose(landmarks, task):
    # 獲取關鍵點
    left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
    right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
    nose = landmarks[mp_pose.PoseLandmark.NOSE.value]
    left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
    right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]

    # 計算手腕距離
    wrist_dist = calculate_distance(left_wrist, right_wrist)
    
    # 動作 1: Baby Shark (雙手合十在胸前)
    if task == "Baby Shark":
        return (wrist_dist < 0.2 and 
                left_wrist.y > nose.y and 
                left_wrist.y < left_shoulder.y + 0.3)

    # 動作 2: Daddy Shark (雙手張開)
    elif task == "Daddy Shark":
        return (wrist_dist > 0.8 and 
                abs(left_wrist.y - left_shoulder.y) < 0.3)

    # 動作 3: Shark Fin (雙手合十舉高)
    elif task == "Shark Fin":
        return (wrist_dist < 0.2 and 
                left_wrist.y < nose.y)

    return False

# --- 主程式 ---

def main():
    cap = cv2.VideoCapture(0)
    cap.set(3, WIDTH)
    cap.set(4, HEIGHT)

    # 初始化音效系統
    sound_gen = SoundGenerator() if SOUND_ENABLED else None

    # 遊戲變數
    state = "MENU"
    score = 0
    game_duration = 30.0
    start_time = 0
    last_warning_time = 0  # 用於倒數警告音效
    
    # 任務變數
    tasks = ["Baby Shark", "Daddy Shark", "Shark Fin"]
    task_instructions = {
        "Baby Shark": "Hands together at Chest!",
        "Daddy Shark": "Open Arms Wide!",
        "Shark Fin": "Hands Up High!"
    }
    current_task = ""
    last_task_change = 0
    feedback_timer = 0
    
    # 視覺效果變數
    score_flash = 0  # 得分時的閃爍效果

    with mp_pose.Pose(min_detection_confidence=0.7, min_tracking_confidence=0.7) as pose:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # 鏡像並轉色
            frame = cv2.flip(frame, 1)
            image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image.flags.writeable = False
            results = pose.process(image)
            image.flags.writeable = True
            image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            # 獲取骨架標記（如果存在）
            landmarks = results.pose_landmarks.landmark if results.pose_landmarks else None

            # 繪製骨架
            if results.pose_landmarks:
                mp_drawing.draw_landmarks(
                    image, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(245, 117, 66), thickness=2, circle_radius=2),
                    mp_drawing.DrawingSpec(color=(245, 66, 230), thickness=2, circle_radius=2)
                )

            # --- 狀態機邏輯 ---

            # 1. 菜單頁面
            if state == "MENU":
                # 確保 BGM 停止
                if sound_gen and sound_gen.bgm_playing:
                    sound_gen.stop_bgm()
                
                # 繪製玩家站位區域（菜單頁面也顯示）
                draw_player_zone(image, landmarks, show_guide=True)
                
                # 半透明遮罩（只在中央區域）
                overlay = image.copy()
                menu_x1, menu_y1 = 100, 180
                menu_x2, menu_y2 = WIDTH - 100, 550
                cv2.rectangle(overlay, (menu_x1, menu_y1), (menu_x2, menu_y2), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)

                draw_text_centered(image, "BABY SHARK AI DANCE", 2.5, (0, 255, 255), 280, 5)
                draw_text_centered(image, "Press 'A' to Start", 1.5, (255, 255, 255), 380, 3)
                
                # 音效狀態提示
                if SOUND_ENABLED:
                    if sound_gen and sound_gen.bgm_path:
                        draw_text_centered(image, "Music: BabySharkDance.mp3 Ready!", 0.8, (0, 255, 0), 450, 2)
                    else:
                        draw_text_centered(image, "Music file not found", 0.8, (0, 165, 255), 450, 2)
                else:
                    draw_text_centered(image, "Sound: OFF (install pygame)", 0.8, (0, 100, 255), 450, 2)
                
                draw_text_centered(image, "Stand in the yellow zone to play!", 0.7, (0, 255, 255), 500, 2)
                draw_text_centered(image, "Press 'Q' to Quit", 0.7, (150, 150, 150), 540, 1)
                
                key = cv2.waitKey(10) & 0xFF
                if key == ord('a') or key == ord('A'):
                    state = "PLAYING"
                    score = 0
                    start_time = time.time()
                    current_task = random.choice(tasks)
                    feedback_timer = 0
                    score_flash = 0
                    last_warning_time = 0
                    
                    # 播放開始音效和背景音樂
                    if sound_gen:
                        sound_gen.play('start')
                        time.sleep(0.3)  # 短暫延遲讓開始音效播放
                        sound_gen.start_bgm()

            # 2. 遊戲進行中
            elif state == "PLAYING":
                elapsed_time = time.time() - start_time
                remaining_time = max(0, game_duration - elapsed_time)

                # 繪製玩家站位區域
                player_in_zone = draw_player_zone(image, landmarks, show_guide=True)

                # 倒數最後 5 秒的警告音效
                if remaining_time <= 5 and remaining_time > 0:
                    current_second = int(remaining_time)
                    if current_second != last_warning_time and current_second > 0:
                        last_warning_time = current_second
                        if sound_gen:
                            sound_gen.play('warning')

                # 檢查時間是否結束
                if remaining_time <= 0:
                    state = "GAMEOVER"
                    if sound_gen:
                        sound_gen.stop_bgm()
                        sound_gen.play('gameover')

                # 得分閃爍效果
                if score_flash > 0:
                    # 畫面邊緣閃爍金色
                    flash_intensity = int(score_flash * 25)
                    cv2.rectangle(image, (0, 0), (WIDTH, 20), (0, 255, 255), -1)
                    cv2.rectangle(image, (0, HEIGHT-20), (WIDTH, HEIGHT), (0, 255, 255), -1)
                    cv2.rectangle(image, (0, 0), (20, HEIGHT), (0, 255, 255), -1)
                    cv2.rectangle(image, (WIDTH-20, 0), (WIDTH, HEIGHT), (0, 255, 255), -1)
                    score_flash -= 1

                # 顯示 UI (時間條)
                cv2.rectangle(image, (50, 50), (WIDTH-50, 100), (200, 200, 200), -1)
                bar_width = int((remaining_time / game_duration) * (WIDTH - 100))
                
                # 時間條顏色：剩餘時間少時變紅
                bar_color = COLOR_BAR if remaining_time > 5 else (0, 0, 255)
                cv2.rectangle(image, (50, 50), (50 + bar_width, 100), bar_color, -1)
                cv2.putText(image, f"Time: {int(remaining_time)}s", (70, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(image, f"Score: {score}", (WIDTH-250, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

                # 繪製音樂指示器
                has_bgm = sound_gen.bgm_path is not None if sound_gen else False
                is_playing = sound_gen.bgm_playing if sound_gen else False
                draw_music_indicator(image, is_playing, has_bgm)

                # 顯示當前任務
                if feedback_timer > 0:
                    # 顯示成功反饋
                    cv2.rectangle(image, (0, 150), (WIDTH, 300), COLOR_SUCCESS, -1)
                    draw_text_centered(image, "GOOD JOB! +1", 2, (255, 255, 255), 240, 4)
                    
                    # 額外的星星效果
                    star_positions = [(200, 200), (WIDTH-200, 200), (WIDTH//2-150, 180), (WIDTH//2+150, 180)]
                    for sx, sy in star_positions:
                        cv2.circle(image, (sx + random.randint(-5, 5), sy + random.randint(-5, 5)), 
                                   8, (255, 255, 0), -1)
                    
                    feedback_timer -= 1
                    
                    # 反饋結束後切換任務
                    if feedback_timer == 0:
                        new_task = random.choice([t for t in tasks if t != current_task])
                        current_task = new_task
                        if sound_gen:
                            sound_gen.play('task_change')
                else:
                    # 顯示任務提示
                    cv2.rectangle(image, (0, 150), (WIDTH, 300), (0, 0, 0), -1)
                    draw_text_centered(image, current_task, 2, (0, 255, 255), 220, 4)
                    draw_text_centered(image, task_instructions[current_task], 1, (200, 200, 200), 270, 2)

                    # 只有當玩家在區域內時才檢測動作
                    if results.pose_landmarks and player_in_zone:
                        if check_pose(results.pose_landmarks.landmark, current_task):
                            score += 1
                            feedback_timer = 20
                            score_flash = 10  # 啟動閃爍效果
                            
                            # 播放得分音效
                            if sound_gen:
                                sound_gen.play('score')

            # 3. 遊戲結束
            elif state == "GAMEOVER":
                # 確保 BGM 停止
                if sound_gen and sound_gen.bgm_playing:
                    sound_gen.stop_bgm()
                
                # 繪製玩家站位區域
                draw_player_zone(image, landmarks, show_guide=False)
                
                # 半透明遮罩
                overlay = image.copy()
                cv2.rectangle(overlay, (0, 0), (WIDTH, HEIGHT), (0, 0, 100), -1)
                cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)

                draw_text_centered(image, "TIME'S UP!", 2.5, (255, 255, 255), 200, 5)
                draw_text_centered(image, f"Final Score: {score}", 2, (0, 255, 0), 350, 4)
                
                # 根據分數顯示評價
                if score >= 20:
                    rating = "AMAZING! You're a Shark Master!"
                    rating_color = (0, 255, 255)
                elif score >= 15:
                    rating = "Great Job! Keep Dancing!"
                    rating_color = (0, 255, 0)
                elif score >= 10:
                    rating = "Good Try! Practice More!"
                    rating_color = (0, 165, 255)
                else:
                    rating = "Nice Start! Try Again!"
                    rating_color = (255, 255, 255)
                
                draw_text_centered(image, rating, 1, rating_color, 450, 2)
                draw_text_centered(image, "Press 'A' to Play Again", 1, (200, 200, 200), 550, 2)
                draw_text_centered(image, "Press 'Q' to Quit", 0.8, (150, 150, 150), 620, 1)

                key = cv2.waitKey(10) & 0xFF
                if key == ord('a') or key == ord('A'):
                    state = "PLAYING"
                    score = 0
                    start_time = time.time()
                    current_task = random.choice(tasks)
                    feedback_timer = 0
                    score_flash = 0
                    last_warning_time = 0
                    
                    # 播放開始音效和背景音樂
                    if sound_gen:
                        sound_gen.play('start')
                        time.sleep(0.3)
                        sound_gen.start_bgm()

            # 顯示畫面
            cv2.imshow(WINDOW_NAME, image)

            # 按 Q 退出整個程式
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    # 清理
    if sound_gen:
        sound_gen.stop_bgm()
    cap.release()
    cv2.destroyAllWindows()
    if SOUND_ENABLED:
        pygame.mixer.quit()

if __name__ == "__main__":
    main()