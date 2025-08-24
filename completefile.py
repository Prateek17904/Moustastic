import cv2 as cv
import numpy as np
import mediapipe as mp
import pyautogui
import time
import math
import screen_brightness_control as sbc
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL

# Hand Detector Setup
class HandDetector:
    def __init__(self, detectionCon=0.7, maxHands=1):
        self.handsModule = mp.solutions.hands
        self.hands = self.handsModule.Hands(static_image_mode=False,
                                            max_num_hands=maxHands,
                                            min_detection_confidence=detectionCon)
        self.draw = mp.solutions.drawing_utils

    def findHands(self, img):
        imgRGB = cv.cvtColor(img, cv.COLOR_BGR2RGB)
        self.results = self.hands.process(imgRGB)
        if self.results.multi_hand_landmarks:
            for hand in self.results.multi_hand_landmarks:
                self.draw.draw_landmarks(img, hand, self.handsModule.HAND_CONNECTIONS)
        return img

    def findPosition(self, img, handNo=0):
        lmList = []
        if self.results.multi_hand_landmarks:
            myHand = self.results.multi_hand_landmarks[handNo]
            h, w, _ = img.shape
            for id, lm in enumerate(myHand.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lmList.append((id, cx, cy))
        return lmList

# Volume setup
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volumeControl = interface.QueryInterface(IAudioEndpointVolume)
volRange = volumeControl.GetVolumeRange()
minVol, maxVol = volRange[0], volRange[1]

# Webcam setup
cap = cv.VideoCapture(0)
cap.set(3, 640)
cap.set(4, 480)

detector = HandDetector()
ptime = 0

while True:
    success, img = cap.read()
    img = detector.findHands(img)
    lmList = detector.findPosition(img)

    if lmList:
        # Finger IDs
        x1, y1 = lmList[4][1:]   # Thumb tip
        x2, y2 = lmList[8][1:]   # Index tip
        x3, y3 = lmList[12][1:]  # Middle tip

        # Cursor control
        fingers = [lmList[8][2] < lmList[6][2], lmList[12][2] < lmList[10][2]]
        if fingers == [1, 0]:  # Only index up
            screen_w, screen_h = pyautogui.size()
            cursor_x = np.interp(x2, [0, 640], [0, screen_w])
            cursor_y = np.interp(y2, [0, 480], [0, screen_h])
            pyautogui.moveTo(cursor_x, cursor_y)

        # Left click
        distance_click = math.hypot(x2 - x3, y2 - y3)
        if distance_click < 30:
            pyautogui.click()
            time.sleep(0.2)

        # Volume Control (Thumb + Index)
        length_vol = math.hypot(x2 - x1, y2 - y1)
        vol = np.interp(length_vol, [30, 150], [minVol, maxVol])
        volumeControl.SetMasterVolumeLevel(vol, None)

        # Brightness Control (Thumb + Middle)
        length_bright = math.hypot(x3 - x1, y3 - y1)
        brightness = np.interp(length_bright, [30, 150], [0, 100])
        sbc.set_brightness(int(brightness))

        # Draw lines and circles
        cv.line(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv.circle(img, ((x1 + x2) // 2, (y1 + y2) // 2), 10, (0, 255, 0), cv.FILLED)
        cv.putText(img, f'Volume: {int(np.interp(length_vol, [30, 150], [0, 100]))}%', (10, 50),
                   cv.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv.putText(img, f'Brightness: {int(brightness)}%', (10, 80),
                   cv.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

    # FPS Display
    ctime = time.time()
    fps = 1 / (ctime - ptime) if ctime != ptime else 0
    ptime = ctime
    cv.putText(img, f'FPS: {int(fps)}', (500, 30), cv.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)

    cv.imshow("Gesture Control", img)
    if cv.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv.destroyAllWindows()
