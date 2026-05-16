import cv2
import face_recognition
import pickle
import numpy as np
import os
from PIL import Image

def register_student():
    print("="*50)
    print(" 🚀 JES - DIAGNOSTIC REGISTRATION")
    print("="*50)
    
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ ERROR: Camera blocked. Close other apps and try again.")
        return

    print("\n📸 Look at the camera. Ensure your face is bright and clear.")
    print("👉 PRESS THE 'SPACEBAR' TO SCAN YOUR FACE.")

    while True:
        ret, frame = cap.read()
        if not ret: continue

        display_frame = frame.copy()
        cv2.putText(display_frame, "PRESS SPACE", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
        cv2.imshow("JES Registration", display_frame)

        key = cv2.waitKey(1)
        
        if key % 256 == 32: # SPACEBAR
            print("\n⚙️ Rebuilding image memory using PIL...")
            
            # 🛑 THE ULTIMATE MEMORY REBUILD 🛑
            # 1. Convert OpenCV BGR to RGB
            rgb_cv = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # 2. Force PIL to rebuild the image from scratch in pure Python memory
            pil_image = Image.fromarray(rgb_cv).convert('RGB')
            
            # 3. Convert back to a strict Numpy array for dlib
            safe_rgb = np.array(pil_image, dtype=np.uint8)
            
            # 4. Final verification layer
            safe_rgb = np.ascontiguousarray(safe_rgb)
            
            print(f"🔍 DEBUG: Shape={safe_rgb.shape}, Type={safe_rgb.dtype}, Contiguous={safe_rgb.flags['C_CONTIGUOUS']}")
            
            try:
                print("🧠 Sending to AI Engine...")
                face_locations = face_recognition.face_locations(safe_rgb)
                
                if len(face_locations) == 0:
                    print("⚠️ No face detected! Move to better lighting and press SPACE again.")
                    continue
                elif len(face_locations) > 1:
                    print("⚠️ Multiple faces detected! Stand alone and press SPACE again.")
                    continue
                
                face_encodings = face_recognition.face_encodings(safe_rgb, face_locations)
                
                if face_encodings:
                    cv2.destroyAllWindows()
                    name = input("\n✅ FACE SCANNED! Type your EXACT NAME and press ENTER: ")
                    
                    encs, names = [], []
                    if os.path.exists("memory.pickle"):
                        with open("memory.pickle", "rb") as f:
                            encs, names = pickle.load(f)
                    
                    encs.append(face_encodings[0])
                    names.append(name)
                    
                    with open("memory.pickle", "wb") as f:
                        pickle.dump((encs, names), f)
                    
                    print(f"\n🎉 SUCCESS: {name} is registered!")
                    break
            except Exception as e:
                print(f"❌ CRASH REPORT: {e}")
            
        elif key % 256 == 27: # ESC
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    register_student()