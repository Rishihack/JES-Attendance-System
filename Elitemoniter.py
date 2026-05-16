import cv2
import face_recognition
import pandas as pd
import numpy as np
import os, pickle, threading, time
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from datetime import datetime, time as dt_time

# Protects your Excel file from corrupting if both cameras scan at the same time
excel_lock = threading.Lock()

def get_desktop_cameras():
    print("🔍 Hunting for active USB webcams...")
    working_cams = []
    for i in range(5):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            ret, _ = cap.read()
            if ret:
                working_cams.append(i)
                print(f"✅ Camera secured at Port {i}")
        cap.release()
        if len(working_cams) == 2: break
    return working_cams

class JesMasterSystem:
    def __init__(self, root, cams):
        self.root = root
        self.root.title("JES SECURE MONITOR - COMPLETE EDITION")
        self.root.geometry("1400x900")
        self.root.configure(bg="#0a0a0f")

        # THE ANTI-SPAM LOCK
        self.scanned_today = {"IN": set(), "OUT": set(), "LATE": set()}

        if not os.path.exists("memory.pickle"):
            messagebox.showerror("Error", "No brain found! Run RegisterStudent.py first.")
            root.destroy()
            return

        with open("memory.pickle", "rb") as f:
            self.known_encs, self.known_names = pickle.load(f)

        tk.Label(root, text=" CIVIL ENGINEERING | SMART ATTENDANCE DASHBOARD ", 
                 font=("Arial", 22, "bold"), bg="#0f0f1a", fg="#00ff96", pady=20).pack(fill=tk.X)

        cam_frame = tk.Frame(root, bg="#0a0a0f")
        cam_frame.pack(pady=10)
        
        self.view1 = tk.Label(cam_frame, bg="black", text="STARTING CAM...", fg="white", width=80, height=25)
        self.view1.pack(side=tk.LEFT, padx=10)
        self.view2 = tk.Label(cam_frame, bg="black", text="STARTING CAM...", fg="white", width=80, height=25)
        self.view2.pack(side=tk.LEFT, padx=10)

        style = ttk.Style()
        style.configure("Treeview", rowheight=30, font=('Arial', 11))
        style.configure("Treeview.Heading", font=('Arial', 12, 'bold'))

        self.tree = ttk.Treeview(root, columns=("Name", "Date", "In", "Out", "Status"), show='headings', height=10)
        for col in ("Name", "Date", "In", "Out", "Status"):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=220, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        self.stop = threading.Event()
        
        if len(cams) > 0:
            threading.Thread(target=self.stream_camera, args=(cams[0], self.view1), daemon=True).start()
        if len(cams) > 1:
            threading.Thread(target=self.delayed_start, args=(cams[1], self.view2), daemon=True).start()

    def delayed_start(self, cid, label):
        time.sleep(2.5) 
        self.stream_camera(cid, label)

    def check_time_rules(self):
        now = datetime.now().time()
        
        # JES STRICT SCHOOL RULES
        in_start, in_end = dt_time(9, 0), dt_time(11, 0)
        out_start, out_end = dt_time(16, 30), dt_time(18, 0)

        if in_start <= now <= in_end: return "IN", "STATUS: OPEN (IN)", (0, 255, 0) 
        elif out_start <= now <= out_end: return "OUT", "STATUS: OPEN (OUT)", (0, 255, 0) 
        else: return "LATE", "STATUS: CLOSED (LATE)", (0, 0, 255) 

    def stream_camera(self, cid, label):
        cap = cv2.VideoCapture(cid, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        if not cap.isOpened():
            label.config(text=f"ERROR: CAM {cid} BLOCKED", fg="red")
            return

        process_this_frame = True

        while not self.stop.is_set():
            ret, frame = cap.read()
            if not ret: continue
            
            frame = cv2.resize(frame, (640, 480))
            slot, status_text, status_color = self.check_time_rules()

            cv2.rectangle(frame, (0, 0), (640, 50), (0, 0, 0), -1)
            cv2.putText(frame, status_text, (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)

            if process_this_frame:
                small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
                rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
                
                try:
                    face_locations = face_recognition.face_locations(rgb_small_frame)
                    face_names = []
                    
                    if len(face_locations) > 0:
                        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
                        
                        for face_encoding in face_encodings:
                            matches = face_recognition.compare_faces(self.known_encs, face_encoding, tolerance=0.55)
                            name = "UNKNOWN"
                            
                            if True in matches:
                                distances = face_recognition.face_distance(self.known_encs, face_encoding)
                                best_match_idx = np.argmin(distances)
                                name = self.known_names[best_match_idx]
                                
                                # Logs the student whether they are IN, OUT, or LATE
                                if name not in self.scanned_today[slot]:
                                    self.scanned_today[slot].add(name) 
                                    threading.Thread(target=self.log_attendance, args=(name, slot), daemon=True).start()
                                
                            face_names.append(name)
                except Exception as e:
                    print(f"Vision Error: {e}")
                    face_locations, face_names = [], []

            process_this_frame = not process_this_frame 

            for (top, right, bottom, left), name in zip(face_locations, face_names):
                top *= 2; right *= 2; bottom *= 2; left *= 2
                
                if name != "UNKNOWN" and name in self.scanned_today.get(slot, set()):
                    box_color = (255, 150, 0) # Blue indicator that they are logged for this slot
                    display_name = f"{name} (LOGGED)"
                else:
                    box_color = (0, 255, 0) if name != "UNKNOWN" else (0, 0, 255)
                    display_name = name
                
                cv2.rectangle(frame, (left, top), (right, bottom), box_color, 2)
                cv2.rectangle(frame, (left, bottom - 30), (right, bottom), box_color, cv2.FILLED)
                cv2.putText(frame, display_name, (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            img_tk = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
            label.config(image=img_tk, text="") 
            label.image = img_tk

    def log_attendance(self, name, slot):
        name = str(name)
        date = datetime.now().strftime("%d-%m-%Y")
        path = f"Attendance_Records/LogBook_{date}.xlsx"
        current_time = datetime.now().strftime("%H:%M:%S")
        
        with excel_lock:
            if not os.path.exists("Attendance_Records"): os.makedirs("Attendance_Records")
            
            if os.path.exists(path):
                df = pd.read_excel(path, dtype={'Name': str, 'Date': str})
            else:
                df = pd.DataFrame(columns=['Name', 'Date', 'In', 'Out', 'Status'])
            
            # 🛑 THE FIX: Force 'nan' strings back to completely empty strings
            df['In'] = df['In'].astype(str).replace('nan', '')
            df['Out'] = df['Out'].astype(str).replace('nan', '')
            df['Name'] = df['Name'].astype(str)

            idx = df.index[(df['Name'] == name) & (df['Date'] == date)].tolist()
            
            if not idx:
                time_in = current_time if slot in ["IN", "LATE"] else ""
                time_out = current_time if slot == "OUT" else ""
            else:
                row_idx = idx[0]
                time_in = df.at[row_idx, 'In']
                time_out = df.at[row_idx, 'Out']
                
                if slot in ["IN", "LATE"] and time_in == "":
                    time_in = current_time
                    df.at[row_idx, 'In'] = time_in
                elif slot == "OUT" and time_out == "":
                    time_out = current_time
                    df.at[row_idx, 'Out'] = time_out

            # 🛑 THE ULTIMATE STATUS SOLVER 🛑
            has_in = time_in != "" and str(time_in).lower() != "nan"
            has_out = time_out != "" and str(time_out).lower() != "nan"

            if has_in and has_out:
                final_status = "COMPLETE"
            elif has_in and not has_out:
                final_status = "LATE" if slot == "LATE" else "PARTIAL"
            elif not has_in and has_out:
                final_status = "MISSING IN"
            else:
                final_status = "ERROR"

            if not idx:
                new_row = {'Name': name, 'Date': date, 'In': time_in, 'Out': time_out, 'Status': final_status}
                df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            else:
                df.at[row_idx, 'Status'] = final_status

            df.to_excel(path, index=False)
            
            self.root.after(0, lambda: self.refresh_table(name, date, time_in, time_out, final_status))

    def refresh_table(self, name, date, time_in, time_out, status):
        for item in self.tree.get_children():
            if self.tree.item(item)['values'][0] == name: self.tree.delete(item)
        self.tree.insert("", 0, values=(name, date, time_in, time_out, status))

if __name__ == "__main__":
    active_cameras = get_desktop_cameras()
    if not active_cameras:
        print("\n❌ CRITICAL ERROR: No cameras detected. Unplug and replug your webcams.")
        time.sleep(5)
    else:
        root = tk.Tk()
        app = JesMasterSystem(root, active_cameras)
        root.mainloop()