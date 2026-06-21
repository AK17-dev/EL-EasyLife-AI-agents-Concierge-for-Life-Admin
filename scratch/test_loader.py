import sys
import os

sys.path.append(os.getcwd())
sys.path.append(os.path.join(os.getcwd(), "el", "agents"))

try:
    import calendar
    print("Successfully imported calendar")
    print("calendar attributes:", dir(calendar))
    print("calendar.root_agent exists:", hasattr(calendar, "root_agent"))
except Exception as e:
    print("Error importing calendar:", e)
