"""
sir.py — Entry point
Run this file to start Sir.
"""

import sys
import os

# Clear all cached .pyc files on startup so updates always take effect
import shutil
for root, dirs, files in os.walk(os.path.dirname(os.path.abspath(__file__))):
    for d in dirs:
        if d == "__pycache__":
            shutil.rmtree(os.path.join(root, d))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pyautogui
from ui.widget import SirWidget

if __name__ == "__main__":
    pyautogui.FAILSAFE = True
    SirWidget()
