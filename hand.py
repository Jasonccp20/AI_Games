import cv2
import mediapipe as mp

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# 初始化模型
# static_image_mode=False 表示處理視頻流
# max_num_hands=2 最多檢測兩隻手
# min_detection_confidence=0.5 檢測置信度閾值
with mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5) as hands:

    cap = cv2.VideoCapture(0) # 打開攝像頭

    while cap.isOpened():
        success, image = cap.read()
        if not success:
            break

        # MediaPipe 需要 RGB 格式
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False # 提高性能
        
        results = hands.process(image)

        # 畫圖準備
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # 繪製骨架
                mp_drawing.draw_landmarks(
                    image, hand_landmarks, mp_hands.HAND_CONNECTIONS)

        cv2.imshow('MediaPipe Hands', image)
        if cv2.waitKey(5) & 0xFF == 27: # 按 ESC 退出
            break

    cap.release()
    cv2.destroyAllWindows()