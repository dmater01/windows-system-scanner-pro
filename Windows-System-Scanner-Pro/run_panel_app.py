#!/usr/bin/env python3
"""
Startup script for Windows System Scanner Pro - Panel Version

This script launches the Panel-based GUI application.

Usage:
    python run_panel_app.py [options]

Options:
    --port PORT         Port to run the server on (default: 5000)
    --address ADDRESS   Address to bind to (default: 0.0.0.0)
    --dev              Run in development mode with autoreload
    --show             Automatically open browser
"""

import sys
import os
import argparse

# Add src directory to path
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import panel as pn

def main():
    """Main entry point for the application."""

    parser = argparse.ArgumentParser(description='Windows System Scanner Pro - Panel Version')
    parser.add_argument('--port', type=int, default=5000, help='Port to run the server on')
    parser.add_argument('--address', type=str, default='0.0.0.0', help='Address to bind to')
    parser.add_argument('--dev', action='store_true', help='Run in development mode')
    parser.add_argument('--show', action='store_true', help='Automatically open browser')

    args = parser.parse_args()

    # Import the app after setting up the path
    try:
        from src.app_gui_panel import create_app
        print("✓ Successfully imported Panel application")
    except ImportError as e:
        print(f"✗ Failed to import application: {e}")
        print("\nMake sure you have installed all dependencies:")
        print("  pip install -r requirements.txt")
        sys.exit(1)

    # Create the application
    try:
        app = create_app()
        print("✓ Application created successfully")
    except Exception as e:
        print(f"✗ Failed to create application: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Server configuration
    print(f"\n{'='*60}")
    print("Windows System Scanner Pro - Panel Edition")
    print(f"{'='*60}")
    print(f"Server: http://{args.address}:{args.port}")
    print(f"Development mode: {'Yes' if args.dev else 'No'}")
    print(f"{'='*60}\n")

    # Start the server
    try:
        pn.serve(
            app,
            port=args.port,
            address=args.address,
            title='Windows System Scanner Pro',
            show=args.show,
            autoreload=args.dev,
            websocket_origin='*'
        )
    except KeyboardInterrupt:
        print("\n\nShutting down server...")
    except Exception as e:
        print(f"\n✗ Server error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
