# -*- coding: utf-8 -*-
"""
Created on Sun Mar  8 21:19:47 2026

@author: prash
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import sqlite3
import pandas as pd
from datetime import datetime
import os
from PIL import Image, ImageTk
import pytesseract
import easyocr
import cv2
import numpy as np

class TankerOCRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Tanker Booking OCR Desktop App")
        self.root.geometry("1200x800")
        
        # Initialize OCR
        self.reader = easyocr.Reader(['en'])
        
        # Initialize database
        self.init_database()
        
        # Create UI
        self.create_widgets()
    
    def init_database(self):
        self.conn = sqlite3.connect('tanker_bookings.db')
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS tanker_bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                vehicle_number TEXT,
                capacity_liters INTEGER,
                category TEXT,
                source_image TEXT,
                ocr_confidence REAL,
                created_at TEXT
            )
        ''')
        self.conn.commit()
    
    def create_widgets(self):
        # Notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Import Tab
        self.import_frame = ttk.Frame(notebook)
        notebook.add(self.import_frame, text="📁 Import & OCR")
        self.create_import_tab()
        
        # Verify Tab
        self.verify_frame = ttk.Frame(notebook)
        notebook.add(self.verify_frame, text="✅ Verify Records")
        self.create_verify_tab()
        
        # Reports Tab
        self.report_frame = ttk.Frame(notebook)
        notebook.add(self.report_frame, text="📊 Reports")
        self.create_reports_tab()
    
    def create_import_tab(self):
        # File selection
        ttk.Label(self.import_frame, text="Select Image Files/Folder:").pack(pady=5)
        
        file_frame = ttk.Frame(self.import_frame)
        file_frame.pack(fill='x', padx=20, pady=5)
        
        self.selected_files = []
        self.file_listbox = tk.Listbox(file_frame, height=8)
        self.file_listbox.pack(side='left', fill='both', expand=True)
        
        btn_frame = ttk.Frame(file_frame)
        btn_frame.pack(side='right', padx=10)
        
        ttk.Button(btn_frame, text="📁 Select Files", 
                  command=self.select_files).pack(pady=2)
        ttk.Button(btn_frame, text="📂 Select Folder", 
                  command=self.select_folder).pack(pady=2)
        
        # Process button
        ttk.Button(self.import_frame, text="🚀 Run OCR Processing", 
                  command=self.process_images).pack(pady=20)
    
    def create_verify_tab(self):
        # Treeview for verification
        columns = ('id', 'date', 'vehicle', 'capacity', 'category', 'confidence', 'action')
        self.verify_tree = ttk.Treeview(self.verify_frame, columns=columns, show='headings')
        
        for col in columns:
            self.verify_tree.heading(col, text=col.title())
            self.verify_tree.column(col, width=100)
        
        self.verify_tree.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Buttons
        btn_frame = ttk.Frame(self.verify_frame)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="✅ Approve Selected", 
                  command=self.approve_selected).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="❌ Delete Selected", 
                  command=self.delete_selected).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="🔄 Refresh", 
                  command=self.refresh_verify).pack(side='left', padx=5)
    
    def create_reports_tab(self):
        # Date range selection
        date_frame = ttk.Frame(self.report_frame)
        date_frame.pack(pady=10)
        
        ttk.Label(date_frame, text="From:").pack(side='left')
        self.from_date = ttk.Entry(date_frame, width=12)
        self.from_date.insert(0, "2026-01-01")
        self.from_date.pack(side='left', padx=5)
        
        ttk.Label(date_frame, text="To:").pack(side='left', padx=(20,0))
        self.to_date = ttk.Entry(date_frame, width=12)
        self.to_date.insert(0, "2026-03-31")
        self.to_date.pack(side='left', padx=5)
        
        # Generate report button
        ttk.Button(self.report_frame, text="📊 Generate Report", 
                  command=self.generate_report).pack(pady=10)
        
        # Results display
        self.results_text = tk.Text(self.report_frame, height=20, width=80)
        self.results_text.pack(pady=10, padx=10, fill='both', expand=True)
    
    def select_files(self):
        files = filedialog.askopenfilenames(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.tiff *.bmp")]
        )
        self.selected_files.extend(files)
        self.update_file_list()
    
    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            import glob
            files = glob.glob(os.path.join(folder, "*.jpg")) + \
                   glob.glob(os.path.join(folder, "*.png")) + \
                   glob.glob(os.path.join(folder, "*.jpeg"))
            self.selected_files.extend(files)
            self.update_file_list()
    
    def update_file_list(self):
        self.file_listbox.delete(0, tk.END)
        for f in self.selected_files:
            self.file_listbox.insert(tk.END, os.path.basename(f))
    
    def process_images(self):
        if not self.selected_files:
            messagebox.showwarning("No files", "Please select images first!")
            return
        
        for file_path in self.selected_files:
            try:
                self.extract_tanker_data(file_path)
            except Exception as e:
                print(f"Error processing {file_path}: {e}")
        
        messagebox.showinfo("Success", "OCR processing completed! Check Verify tab.")
        self.refresh_verify()
    
    def extract_tanker_data(self, image_path):
        # Load and preprocess image
        img = cv2.imread(image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # OCR with EasyOCR
        results = self.reader.readtext(gray)
        
        # Extract text blocks
        text_lines = []
        for (bbox, text, conf) in results:
            text_lines.append((text.lower(), conf))
        
        # Parse vehicle numbers, capacities, categories
        bookings = self.parse_bookings(text_lines, image_path)
        
        # Save to pending table (for verification)
        for booking in bookings:
            self.conn.execute('''
                INSERT INTO tanker_bookings (date, vehicle_number, capacity_liters, 
                category, source_image, ocr_confidence, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (booking['date'], booking['vehicle'], booking['capacity'], 
                  booking['category'], image_path, booking['confidence'], 
                  datetime.now().isoformat()))
        
        self.conn.commit()
    
    def parse_bookings(self, text_lines, image_path):
        bookings = []
        date = datetime.now().strftime("%Y-%m-%d")  # Default date
        
        for i, (text, conf) in enumerate(text_lines):
            # Vehicle number pattern (Indian format)
            vehicle_match = self.find_vehicle_number(text)
            if vehicle_match:
                capacity = self.find_capacity(text_lines[i:i+3])
                category = self.find_category(text_lines[i:i+3])
                
                bookings.append({
                    'date': date,
                    'vehicle': vehicle_match,
                    'capacity': capacity,
                    'category': category,
                    'confidence': conf
                })
        
        return bookings
    
    def find_vehicle_number(self, text):
        import re
        # Indian vehicle number pattern
        pattern = r'\b([A-Z]{2}\d{1,2}[A-Z]{0,2}\d{4})\b'
        match = re.search(pattern, text.upper())
        return match.group(1) if match else None
    
    def find_capacity(self, lines):
        capacities = []
        for line in lines:
            if any(word in line for word in ['10k', '10000', '10 kl', '10k l']):
                return 10000
            elif any(word in line for word in ['5k', '5000', '5 kl', '5k l']):
                return 5000
        return 10000  # Default
    
    def find_category(self, lines):
        for line in lines:
            if 'com' in line or 'commercial' in line:
                return 'Commercial'
        return 'Booking'
    
    def refresh_verify(self):
        # Clear tree
        for item in self.verify_tree.get_children():
            self.verify_tree.delete(item)
        
        # Load pending records
        cursor = self.conn.execute('''
            SELECT id, date, vehicle_number, capacity_liters, category, ocr_confidence
            FROM tanker_bookings ORDER BY created_at DESC LIMIT 100
        ''')
        
        for row in cursor:
            self.verify_tree.insert('', 'end', values=row)
    
    def approve_selected(self):
        selected = self.verify_tree.selection()
        if not selected:
            return
        
        for item in selected:
            record_id = self.verify_tree.item(item)['values'][0]
            # Mark as approved (could add status column)
            print(f"Approved record {record_id}")
        
        self.refresh_verify()
    
    def delete_selected(self):
        selected = self.verify_tree.selection()
        if not selected:
            return
        
        if messagebox.askyesno("Confirm", "Delete selected records?"):
            for item in selected:
                record_id = self.verify_tree.item(item)['values'][0]
                self.conn.execute('DELETE FROM tanker_bookings WHERE id = ?', (record_id,))
            self.conn.commit()
            self.refresh_verify()
    
    def generate_report(self):
        from_date = self.from_date.get()
        to_date = self.to_date.get()
        
        # Generate summary
        df = pd.read_sql_query('''
            SELECT 
                capacity_liters,
                category,
                COUNT(*) as count
            FROM tanker_bookings 
            WHERE date BETWEEN ? AND ?
            GROUP BY capacity_liters, category
        ''', self.conn, params=(from_date, to_date))
        
        # Calculate totals
        total_booking = df[df['category']=='Booking']['count'].sum()
        total_commercial = df[df['category']=='Commercial']['count'].sum()
        
        # Display results
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, f"🚀 Tanker Consumption Report: {from_date} to {to_date}\n\n")
        
        if not df.empty:
            self.results_text.insert(tk.END, df.to_string(index=False))
            self.results_text.insert(tk.END, f"\n\n📈 SUMMARY:\n")
            self.results_text.insert(tk.END, f"Total Booking Tankers: {total_booking}\n")
            self.results_text.insert(tk.END, f"Total Commercial Tankers: {total_commercial}\n")
            self.results_text.insert(tk.END, f"Grand Total: {total_booking + total_commercial}\n\n")
            
            # Export to Excel
            summary_df = pd.DataFrame({
                'Metric': ['10k Booking', '10k Commercial', '5k Booking', '5k Commercial', 
                          'Total Booking', 'Total Commercial', 'Grand Total'],
                'Value': [df[(df['capacity_liters']==10000) & (df['category']=='Booking')]['count'].sum(),
                         df[(df['capacity_liters']==10000) & (df['category']=='Commercial')]['count'].sum(),
                         df[(df['capacity_liters']==5000) & (df['category']=='Booking')]['count'].sum(),
                         df[(df['capacity_liters']==5000) & (df['category']=='Commercial')]['count'].sum(),
                         total_booking, total_commercial, total_booking + total_commercial]
            })
            
            filename = f"tanker_report_{from_date}_to_{to_date}.xlsx"
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                df.to_excel(writer, sheet_name='Details', index=False)
            
            self.results_text.insert(tk.END, f"\n💾 Excel report exported: {filename}")
        else:
            self.results_text.insert(tk.END, "No data found for selected date range.")

if __name__ == "__main__":
    root = tk.Tk()
    app = TankerOCRApp(root)
    root.mainloop()
