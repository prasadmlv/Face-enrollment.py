# fixed final
import os
import cv2
import face_recognition
from threading import Thread, Lock

# ─── USER CONFIG ────────────────────────────────────────────────────────────
BASE_DIR = 'known_faces'
NAME     = input("Enter your name (no spaces): ").strip()
OUT_DIR  = os.path.join(BASE_DIR, NAME)
os.makedirs(OUT_DIR, exist_ok=True)
POSES = [
    ("front_center", "Look Straight Ahead"),
    ("front_up",     "Tilt Head Up"),
    ("front_down",   "Tilt Head Down"),
    ("left_center",  "Turn Head Left"),
    ("left_up",      "Turn Left & Tilt Up"),
    ("left_down",    "Turn Left & Tilt Down"),
    ("right_center", "Turn Head Right"),
    ("right_up",     "Turn Right & Tilt Up"),
    ("right_down",   "Turn Right & Tilt Down"),
    ("chin_up",      "Smile"),
    ("casual_far",   "Step a bit farther away"),
    ("one_last",     "One last click")
]
TOTAL = len(POSES)

# Colors
FILLED_COLOR = (0,200,0)
EMPTY_COLOR  = (100,100,100)
TEXT_COLOR   = (255,255,255)


def draw_progress_ring(img, filled, total, center, radius, thickness=8):
    step = 360 / total
    for i in range(total):
        start = 90 - (i+1)*step
        end   = 90 - i*step
        color = FILLED_COLOR if i < filled else EMPTY_COLOR
        cv2.ellipse(img, center, (radius, radius), 0,
                    start, end, color, thickness)


# ─── THREADED CAPTURE ─────────────────────────────────────────────────────────
class VideoCaptureAsync:
    def __init__(self, src=0):
        self.cap     = cv2.VideoCapture(src)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.grabbed, self.frame = self.cap.read()
        self.started = False
        self.lock    = Lock()

    def start(self):
        if self.started: return self
        self.started = True
        Thread(target=self._update, daemon=True).start()
        return self

    def _update(self):
        while self.started:
            grabbed, frame = self.cap.read()
            with self.lock:
                self.grabbed, self.frame = grabbed, frame

    def read(self):
        with self.lock:
            return self.grabbed, self.frame

    def stop(self):
        self.started = False
        self.cap.release()


# ─── MAIN CAPTURE ─────────────────────────────────────────────────────────────
def manual_capture():
    vs = VideoCaptureAsync(0).start()
    print(f"\nStarting manual capture of {TOTAL} poses. SPACE=Snap, ESC=Quit.\n")
    filled = 0

    while filled < TOTAL:
        tag, prompt = POSES[filled]

        while True:
            grabbed, frame = vs.read()
            if not grabbed or frame is None:
                cv2.waitKey(10)
                continue

            display = frame.copy()
            h, w     = display.shape[:2]

            # ● 1) detect on a half-size frame
            small = cv2.resize(frame, (0,0), fx=0.5, fy=0.5)
            boxes = face_recognition.face_locations(small)  # HOG on ½ res

            # ● 2) scale boxes back up
            full_boxes = []
            for top, right, bottom, left in boxes:
                full_boxes.append((
                    top*2, right*2, bottom*2, left*2
                ))

            # ● 3) draw & status
            if full_boxes:
                for top, right, bottom, left in full_boxes:
                    cv2.rectangle(display,
                                  (left, top),
                                  (right, bottom),
                                  FILLED_COLOR, 2)
                status, stat_col = "Face detected ✅", FILLED_COLOR
            else:
                status, stat_col = "No face detected ❌", (0,0,255)

            cv2.putText(display, status, (10,40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, stat_col, 2)

            # ● 4) prompt & ring
            cv2.putText(display,
                        f"Pose {filled+1}/{TOTAL}: {prompt}",
                        (10,80), cv2.FONT_HERSHEY_SIMPLEX, 1.0, TEXT_COLOR, 2)
            cv2.putText(display,
                        "SPACE=Capture | ESC=Quit",
                        (10, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)
            ring_r = int(h * 0.12)
            ring_c = (w - ring_r - 20, ring_r + 20)
            draw_progress_ring(display, filled, TOTAL, ring_c, ring_r)

            cv2.imshow("Manual Face Capture", display)
            key = cv2.waitKey(1) & 0xFF

            if key == 27:  # ESC
                vs.stop()
                cv2.destroyAllWindows()
                return

            if key == 32:  # SPACE
                if not full_boxes:
                    print("⚠️  No face detected! Align and try again.")
                    continue

                # crop first detected face (with padding)
                top, right, bottom, left = full_boxes[0]
                fh, fw = bottom-top, right-left
                pad_y, pad_x = int(fh*0.3), int(fw*0.3)
                t = max(0, top-pad_y)
                b = min(h, bottom+pad_y)
                l = max(0, left-pad_x)
                r = min(w, right+pad_x)

                face_crop = frame[t:b, l:r]
                face_crop = cv2.resize(face_crop, (150,150))

                fname = f"{tag}.jpg"
                path  = os.path.join(OUT_DIR, fname)
                cv2.imwrite(path, face_crop)
                print(f"✔ Saved [{filled+1}/{TOTAL}] → {path}")
                filled += 1
                break  # next pose

    vs.stop()
    cv2.destroyAllWindows()
    print(f"\nAll done! {TOTAL} images saved to: {OUT_DIR}")


if __name__ == "__main__":
    manual_capture()

# import os
# import cv2
# import face_recognition
#
# # ─── USER CONFIG ────────────────────────────────────────────────────────────
# BASE_DIR      = 'known_faces'
# NAME          = input("Enter your name (no spaces): ").strip()
# OUT_DIR       = os.path.join(BASE_DIR, NAME)
# os.makedirs(OUT_DIR, exist_ok=True)
#
# POSES = [
#     ("front_center", "Look Straight Ahead"),
#     ("front_up",     "Tilt Head Up"),
#     ("front_down",   "Tilt Head Down"),
#     ("left_center",  "Turn Head Left"),
#     ("left_up",      "Turn Left & Tilt Up"),
#     ("left_down",    "Turn Left & Tilt Down"),
#     ("right_center", "Turn Head Right"),
#     ("right_up",     "Turn Right & Tilt Up"),
#     ("right_down",   "Turn Right & Tilt Down"),
#     ("chin_up",      "Smile")
# ]
# TOTAL = len(POSES)
#
# # quality thresholds
# MIN_SHARPNESS   = 100.0   # varLap < this → too blurry
# MIN_BRIGHTNESS  = 50      # mean gray < this → too dark
# MAX_BRIGHTNESS  = 200     # mean gray > this → too bright
# CENTER_TOLERANCE = 0.25   # face centroid within ±25% of frame center
#
# # Colors
# FILLED_COLOR = (0,200,0)
# EMPTY_COLOR  = (100,100,100)
# TEXT_COLOR   = (255,255,255)
#
#
# def draw_progress_ring(img, filled, total, center, radius, thickness=8):
#     step = 360 / total
#     for i in range(total):
#         # segments fill clockwise from the top
#         start = 90 - (i+1)*step
#         end   = 90 - i*step
#         color = FILLED_COLOR if i < filled else EMPTY_COLOR
#         cv2.ellipse(img, center, (radius, radius), 0,
#                     start, end, color, thickness)
#
#
# def is_sharp(face_img):
#     gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
#     return cv2.Laplacian(gray, cv2.CV_64F).var() >= MIN_SHARPNESS
#
# def is_well_lit(face_img):
#     gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
#     m = gray.mean()
#     return MIN_BRIGHTNESS <= m <= MAX_BRIGHTNESS
#
# def is_centered(box, frame_shape):
#     left, top, right, bottom = box
#     fh, fw = frame_shape[:2]
#     cx, cy = (left+right)/2, (top+bottom)/2
#     # normalized offset from center
#     dx = abs(cx - fw/2) / (fw/2)
#     dy = abs(cy - fh/2) / (fh/2)
#     return dx <= CENTER_TOLERANCE and dy <= CENTER_TOLERANCE
#
#
# def manual_capture():
#     cap = cv2.VideoCapture("rtsp://admin:Ivis123-789@192.168.0.148:554/media/video1")
#     if not cap.isOpened():
#         raise RuntimeError("Cannot open camera (try index=1 if 0 fails).")
#
#     print(f"\nStarting manual capture of {TOTAL} poses. SPACE=Snap, ESC=Quit.\n")
#     filled = 0
#
#     while filled < TOTAL:
#         tag, prompt = POSES[filled]
#
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 continue
#
#             display = frame.copy()
#             h, w     = display.shape[:2]
#
#             # 1) Face‐detection overlay
#             boxes = face_recognition.face_locations(frame)
#             if boxes:
#                 for (top, right, bottom, left) in boxes:
#                     cv2.rectangle(display, (left, top), (right, bottom), FILLED_COLOR, 2)
#                 status, stat_col = "Face detected ✅", FILLED_COLOR
#             else:
#                 status, stat_col = "No face detected ❌", (0,0,255)
#
#             cv2.putText(display, status, (10,40),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.8, stat_col, 2)
#
#             # 2) Pose prompt
#             cv2.putText(display,
#                 f"Pose {filled+1}/{TOTAL}: {prompt}",
#                 (10,80), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 2)
#             cv2.putText(display,
#                 "SPACE=Capture | ESC=Quit",
#                 (10, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)
#
#             # 3) Progress ring (top‐right corner)
#             ring_r = int(h * 0.12)
#             ring_c = (w - ring_r - 20, ring_r + 20)
#             draw_progress_ring(display, filled, TOTAL, ring_c, ring_r)
#
#             cv2.imshow("Manual Face Capture", display)
#             key = cv2.waitKey(1) & 0xFF
#
#             # ESC: abort
#             if key == 27:
#                 print("Aborted by user.")
#                 cap.release()
#                 cv2.destroyAllWindows()
#                 return
#
#             # SPACE: attempt to capture
#             if key == 32:
#                 if not boxes:
#                     print("⚠️  No face detected! Align and try again.")
#                     continue
#
#                 # take the first face
#                 top, right, bottom, left = boxes[0]
#                 fh, fw = bottom-top, right-left
#                 pad_y, pad_x = int(fh*0.3), int(fw*0.3)
#                 H, W = frame.shape[:2]
#                 t = max(0, top-pad_y)
#                 b = min(H, bottom+pad_y)
#                 l = max(0, left-pad_x)
#                 r = min(W, right+pad_x)
#
#                 face_crop = frame[t:b, l:r]
#                 face_crop = cv2.resize(face_crop, (300,300))  # larger for QC
#
#                 # quality checks
#                 if not is_sharp(face_crop):
#                     print("⚠️  Image too blurry — please hold still and retake.")
#                     continue
#                 if not is_well_lit(face_crop):
#                     print("⚠️  Bad lighting (too dark/bright) — adjust lights and retake.")
#                     continue
#                 if not is_centered((l,t,r,b), frame.shape):
#                     print("⚠️  Face not centered — move to center of frame and retake.")
#                     continue
#
#                 # save final 150×150 crop
#                 final = cv2.resize(face_crop, (150,150))
#                 fname = f"{tag}.jpg"
#                 path  = os.path.join(OUT_DIR, fname)
#                 cv2.imwrite(path, final)
#                 print(f"✔ Saved [{filled+1}/{TOTAL}] → {path}")
#                 filled += 1
#                 break  # move to next pose
#
#     cap.release()
#     cv2.destroyAllWindows()
#     print(f"\nAll done! {TOTAL} high-quality images saved to: {OUT_DIR}")
#
#
# if __name__ == "__main__":
#     manual_capture()

# final deployment
# import os
# import cv2
# import face_recognition
#
# # ─── USER CONFIG ────────────────────────────────────────────────────────────
# BASE_DIR = 'known_faces'
# NAME     = input("Enter your name (no spaces): ").strip()
# OUT_DIR  = os.path.join(BASE_DIR, NAME)
# os.makedirs(OUT_DIR, exist_ok=True)
#
# POSES = [
#     ("front_center", "Look Straight Ahead"),
#     ("front_up",     "Tilt Head Up"),
#     ("front_down",   "Tilt Head Down"),
#     ("left_center",  "Turn Head Left"),
#     ("left_up",      "Turn Left & Tilt Up"),
#     ("left_down",    "Turn Left & Tilt Down"),
#     ("right_center", "Turn Head Right"),
#     ("right_up",     "Turn Right & Tilt Up"),
#     ("right_down",   "Turn Right & Tilt Down"),
#     ("chin_up",      "Smile"),
#     ("casual_far",   "Step a bit farther away"),
#     ("one_last",     "One last click")
# ]
# TOTAL = len(POSES)
#
# # Colors
# FILLED_COLOR = (0,200,0)
# EMPTY_COLOR  = (100,100,100)
# TEXT_COLOR   = (255,255,255)
#
#
# def draw_progress_ring(img, filled, total, center, radius, thickness=8):
#     """
#     Draws a segmented ring that fills **clockwise** from the top.
#     Segment i spans from:
#       start_angle = 90° - (i+1)*step
#       end_angle   = 90° - i*step
#     """
#     step = 360 / total
#     for i in range(total):
#         # compute the small CCW arc that corresponds to a CW segment
#         start = 280 - (i+1)*step
#         end   = 280 - i*step
#         color = FILLED_COLOR if i < filled else EMPTY_COLOR
#         cv2.ellipse(img, center, (radius, radius), 0,
#                     start, end, color, thickness)
#
#
# def manual_capture():
#     cap = cv2.VideoCapture(0)
#     if not cap.isOpened():
#         raise RuntimeError("Cannot open camera (try index=1 if 0 fails).")
#
#     print(f"\nStarting manual capture of {TOTAL} poses. SPACE=Snap, ESC=Quit.\n")
#     filled = 0
#
#     while filled < TOTAL:
#         tag, prompt = POSES[filled]
#
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 continue
#
#             display = frame.copy()
#             h, w = display.shape[:2]
#
#             # 1) Face‐detection overlay
#             boxes = face_recognition.face_locations(frame)
#             if boxes:
#                 for top, right, bottom, left in boxes:
#                     cv2.rectangle(display, (left, top), (right, bottom), FILLED_COLOR, 2)
#                 status, stat_col = "Face detected ✅", FILLED_COLOR
#             else:
#                 status, stat_col = "No face detected ❌", (0,0,255)
#
#             cv2.putText(display, status, (10,40),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.8, stat_col, 2)
#
#             # 2) Pose prompt
#             cv2.putText(display,
#                 f"Pose {filled+1}/{TOTAL}: {prompt}",
#                 (10,80), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 2)
#             cv2.putText(display,
#                 "SPACE=Capture | ESC=Quit",
#                 (10, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)
#
#             # 3) Progress ring (top‐right corner)
#             ring_r = int(h * 0.12)
#             ring_c = (w - ring_r - 20, ring_r + 20)
#             draw_progress_ring(display, filled, TOTAL, ring_c, ring_r)
#
#             cv2.imshow("Manual Face Capture", display)
#             key = cv2.waitKey(1) & 0xFF
#
#             # ESC: abort
#             if key == 27:
#                 print("Aborted by user.")
#                 cap.release()
#                 cv2.destroyAllWindows()
#                 return
#
#             # SPACE: capture
#             if key == 32:
#                 if not boxes:
#                     print("⚠️  No face detected! Align and try again.")
#                     continue
#
#                 # crop the first detected face with dynamic padding
#                 top, right, bottom, left = boxes[0]
#                 fh, fw = bottom-top, right-left
#                 pad_y, pad_x = int(fh*0.3), int(fw*0.3)
#                 H, W = frame.shape[:2]
#                 t = max(0, top-pad_y)
#                 b = min(H, bottom+pad_y)
#                 l = max(0, left-pad_x)
#                 r = min(W, right+pad_x)
#
#                 face_crop = frame[t:b, l:r]
#                 face_crop = cv2.resize(face_crop, (150,150))
#
#                 fname = f"{tag}.jpg"
#                 path  = os.path.join(OUT_DIR, fname)
#                 cv2.imwrite(path, face_crop)
#                 print(f"✔ Saved [{filled+1}/{TOTAL}] → {path}")
#                 filled += 1
#                 break  # next pose
#
#     cap.release()
#     cv2.destroyAllWindows()
#     print(f"\nAll done! {TOTAL} images saved to: {OUT_DIR}")
#
#
# if __name__ == "__main__":
#     manual_capture()


# import os
# import face_recognition
# import cv2
# import numpy as np
#
#
# # ─── CONFIG ──────────────────────────────────────────────────────────────────────
# BASE_DIR       = 'known_faces'   # root for all people
# ANGLES         = {
#     'left':  -15,   # yaw ≤ -15° → left profile
#     'front':   5,   # |yaw| < 5° → frontal
#     'right':  15,   # yaw ≥ +15° → right profile
# }
# # ─────────────────────────────────────────────────────────────────────────────────
#
# def get_head_pose(landmarks, frame_size):
#     # 3D model points
#     model_pts = np.array([
#        (0.0, 0.0, 0.0),        # Nose tip
#        (0.0, -330.0, -65.0),   # Chin
#        (-225.0, 170.0, -135.0),# Left eye left corner
#        (225.0, 170.0, -135.0), # Right eye right corner
#        (-150.0, -150.0, -125.0),# Left Mouth corner
#        (150.0, -150.0, -125.0) # Right mouth corner
#     ])
#     image_pts = np.array([
#         landmarks['nose_tip'][0],
#         landmarks['chin'][8],
#         landmarks['left_eye'][0],
#         landmarks['right_eye'][3],
#         landmarks['top_lip'][0],
#         landmarks['bottom_lip'][6]
#     ], dtype='double')
#
#     h, w = frame_size
#     focal = w
#     center = (w/2, h/2)
#     cam_mat = np.array([
#         [focal,    0, center[0]],
#         [0,     focal, center[1]],
#         [0,         0,        1]
#     ], dtype='double')
#     dist = np.zeros((4,1))  # no distortion
#
#     ok, rot_vec, trans_vec = cv2.solvePnP(
#         model_pts, image_pts, cam_mat, dist, flags=cv2.SOLVEPNP_ITERATIVE
#     )
#     if not ok:
#         return None
#
#     rot_mat, _ = cv2.Rodrigues(rot_vec)
#     proj_mat = np.hstack((rot_mat, trans_vec))
#     _, _, _, _, _, _, euler = cv2.decomposeProjectionMatrix(proj_mat)
#     pitch, yaw, roll = euler.flatten()
#     return float(yaw)
#
#
# # ————————————————————————————————————————————————————————————————————————
#
# # 1. Ask name & prepare folder
# name = input("Enter person’s name (no spaces): ").strip()
# if not name:
#     raise ValueError("Name cannot be empty")
#
# person_dir = os.path.join(BASE_DIR, name)
# os.makedirs(person_dir, exist_ok=True)
#
# # track which angles we’ve captured
# captured = {angle: False for angle in ANGLES}
#
# cap = cv2.VideoCapture(0)
# print("\nTurn your head LEFT → FRONT → RIGHT. Press ESC to exit early.\n")
#
# while True:
#     ret, frame = cap.read()
#     if not ret:
#         break
#
#     small = cv2.resize(frame, (0,0), fx=0.5, fy=0.5)
#     rgb   = small[:, :, ::-1]
#     faces = face_recognition.face_landmarks(rgb)
#
#     if faces:
#         yaw = get_head_pose(faces[0], rgb.shape[:2])
#         if yaw is not None:
#             cv2.putText(frame, f"Yaw: {yaw:.1f}°", (20,30),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
#
#             for angle_name, thresh in ANGLES.items():
#                 if not captured[angle_name]:
#                     if (angle_name=='left'  and yaw < thresh) or \
#                        (angle_name=='right' and yaw > thresh) or \
#                        (angle_name=='front' and abs(yaw) < thresh):
#                         fname = f"{angle_name}_{int(abs(yaw))}deg.jpg"
#                         path  = os.path.join(person_dir, fname)
#                         cv2.imwrite(path, frame)
#                         print(f"✔ Captured {angle_name} → {path}")
#                         captured[angle_name] = True
#
#     cv2.imshow("Register Face Angles", frame)
#     key = cv2.waitKey(1)
#     if key == 27 or all(captured.values()):
#         break
#
# cap.release()
# cv2.destroyAllWindows()
#
# print("\nCapture summary for", name, ":", captured)