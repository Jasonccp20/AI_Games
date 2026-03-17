import cv2
import mediapipe as mp
import time

# 1. 初始化 MediaPipe Pose 模組
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# 2. 設定 Pose 模型參數
# static_image_mode=False: 適用於視訊流，模型會嘗試利用上一幀的結果來加速
# model_complexity=1: 模型複雜度 (0=最快/精度低, 1=預設, 2=最慢/精度最高)
# smooth_landmarks=True: 平滑關鍵點，減少抖動
with mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1,
    smooth_landmarks=True,
    enable_segmentation=False, # 如果需要去背或換背景，可設為 True
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5) as pose:

    # 3. 打開攝像頭
    cap = cv2.VideoCapture(0)
    
    # 用於計算 FPS
    prev_time = 0

    while cap.isOpened():
        success, image = cap.read()
        if not success:
            print("無法讀取攝像頭畫面")
            break

        # 4. 圖像預處理
        # MediaPipe 需要 RGB，OpenCV 默認為 BGR
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False # 鎖定內存以提高性能
        
        # 5. 進行推論 (檢測)
        results = pose.process(image)

        # 6. 繪圖準備
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # 7. 繪製檢測結果
        if results.pose_landmarks:
            # 繪製身體骨架連線
            mp_drawing.draw_landmarks(
                image,
                results.pose_landmarks,
                mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style())

        # (選用) 顯示 FPS
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time)
        prev_time = curr_time
        cv2.putText(image, f'FPS: {int(fps)}', (20, 70), 
                    cv2.FONT_HERSHEY_PLAIN, 3, (0, 255, 0), 3)

        # 8. 顯示畫面
        cv2.imshow('MediaPipe Pose', image)
        
        # 按 ESC 退出
        if cv2.waitKey(5) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()