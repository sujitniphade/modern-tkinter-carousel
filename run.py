
"""
main.py - Application Entry Point with Login
"""

def main():
    try:
        print("=" * 60)
        print(" Ageing Voltage Monitor - Alcon Electronics Pvt Ltd")
        print("=" * 60)

        # ✅ Step 1: Show Login + Device Connection Check
        from login.login_gui import LoginWindow
        login = LoginWindow()          
        login_success = login.run()

        if not login_success:
            print("❌ Login cancelled or failed")
            return

        print("✅ Login successful, devices connected")

        from gui.main import ModernVoltageMonitor
        app = ModernVoltageMonitor()

        print("✅ Application started")
        print("=" * 60)

        app.mainloop()

    except KeyboardInterrupt:
        print("\n⚠️ Application interrupted")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()