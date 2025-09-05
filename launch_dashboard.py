"""
Railway Dashboard Launcher

Simple launcher script for the Streamlit railway dashboard application.
"""

import subprocess
import sys
import os
from pathlib import Path

def launch_dashboard():
    """Launch the Streamlit dashboard"""
    
    print("🚄 Railway Traffic Control Center")
    print("=" * 50)
    print("Starting dashboard application...")
    
    # Ensure we're in the right directory
    app_dir = Path(__file__).parent
    os.chdir(app_dir)
    
    # Get Python executable
    python_exe = sys.executable
    
    try:
        # Launch Streamlit with the app
        cmd = [
            python_exe, "-m", "streamlit", "run", "app.py",
            "--server.port", "8501",
            "--server.headless", "true",
            "--browser.gatherUsageStats", "false"
        ]
        
        print(f"Launching command: {' '.join(cmd)}")
        print("Dashboard will be available at: http://localhost:8501")
        print("\nPress Ctrl+C to stop the dashboard")
        print("=" * 50)
        
        # Run the command
        process = subprocess.run(cmd)
        
    except KeyboardInterrupt:
        print("\n\n🛑 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error starting dashboard: {e}")
        print("\nTroubleshooting:")
        print("1. Ensure Streamlit is installed: pip install streamlit")
        print("2. Check that all required modules are available")
        print("3. Run 'python app.py' directly to check for import errors")

if __name__ == "__main__":
    launch_dashboard()
