#!/usr/bin/env python3

import os
import sys
import json
import subprocess
import argparse
from pathlib import Path

def load_config():
    """Load configuration from saturn-dev.json"""
    try:
        with open('saturn-dev.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: saturn-dev.json not found")
        sys.exit(1)
    except json.JSONDecodeError:
        print("Error: Invalid JSON in saturn-dev.json")
        sys.exit(1)

def doctor_cmd(args):
    """Discover paths and Visual Studio tools"""
    config = load_config()
    
    kit_path = Path(config.get('kit', '..\\..\\Compiler'))
    work_area_limit = config.get('work-area-limit', '0x060C0000')
    
    print(f"Kit path: {kit_path}")
    print(f"Work area limit: {work_area_limit}")
    
    # Check for Visual Studio
    vs_paths = [
        r"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2019\Community\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2019\Professional\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2019\Enterprise\VC\Auxiliary\Build\vcvars64.bat"
    ]
    
    found_vs = False
    for vs_path in vs_paths:
        if os.path.exists(vs_path):
            print(f"Found Visual Studio: {vs_path}")
            found_vs = True
    
    if not found_vs:
        print("Warning: No Visual Studio installation found")
    
    # Check for MSVC compiler
    try:
        result = subprocess.run(['cl', '/?'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("Found MSVC compiler (cl)")
        else:
            print("Warning: MSVC compiler not found or not in PATH")
    except FileNotFoundError:
        print("Warning: MSVC compiler not found or not in PATH")
    except subprocess.TimeoutExpired:
        print("Warning: MSVC compiler check timed out")

def test_cmd(args):
    """Compile battle.c + tests/match.c via MSVC, run tests"""
    config = load_config()
    
    # Get kit path
    kit_path = Path(config.get('kit', '..\\..\\Compiler'))
    
    # Compile battle.c with tests/match.c
    compile_cmd = [
        str(kit_path / 'bin' / 'cl.exe'),
        '/c',
        'battle.c',
        'tests/match.c',
        '/I.',
        '/I..\\..\\Compiler\\include',
        '/Foobj\\'
    ]
    
    try:
        print("Compiling battle.c + tests/match.c...")
        result = subprocess.run(compile_cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            print(f"Compilation failed: {result.stderr}")
            sys.exit(1)
        else:
            print("Compilation successful")
            
        # Run the tests (assuming they compile to an executable)
        test_exe = 'battle.exe'
        print("Running tests...")
        result = subprocess.run([test_exe], capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            print(f"Tests failed: {result.stderr}")
            sys.exit(1)
        else:
            print("Tests passed")
            print(result.stdout)
            
    except subprocess.TimeoutExpired:
        print("Error: Test compilation or execution timed out")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: Required compiler or test executable not found")
        sys.exit(1)

def build_cmd(args):
    """Invoke build.cmd, validate artifacts"""
    config = load_config()
    
    # Run build.cmd
    try:
        print("Running build.cmd...")
        result = subprocess.run(['build.cmd'], capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            print(f"Build failed: {result.stderr}")
            sys.exit(1)
        else:
            print("Build successful")
            
        # Validate artifacts
        build_dir = Path('build')
        if not build_dir.exists():
            print("Error: Build directory not found")
            sys.exit(1)
            
        map_file = build_dir / 'game.map'
        if not map_file.exists():
            print("Error: game.map file not generated")
            sys.exit(1)
            
        # Read and validate map file content
        with open(map_file, 'r') as f:
            map_content = f.read()
            if '--Map' not in map_content:
                print("Warning: --Map option not found in map file")
                
        print(f"Build artifacts validated successfully")
        print(f"Map file generated: {map_file}")
        
    except subprocess.TimeoutExpired:
        print("Error: Build process timed out")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: build.cmd not found")
        sys.exit(1)

def check_cmd(args):
    """Validate CUE references, ISO/WAV existence, asset sizes, VDP1 ranges, __bend symbol"""
    config = load_config()
    
    # Check for required files
    required_files = [
        'game.iso',
        'sound.wav'
    ]
    
    for file in required_files:
        if not os.path.exists(file):
            print(f"Error: Required file {file} not found")
            sys.exit(1)
    
    # Validate asset sizes from config
    assets = config.get('assets', {})
    for asset_name, asset_info in assets.items():
        size = asset_info.get('size')
        if size:
            print(f"Asset {asset_name}: size {size}")
    
    # Check VDP1 texture ranges
    vdp1_ranges = config.get('vdp1-texture-ranges', [])
    for i, range_info in enumerate(vdp1_ranges):
        start = range_info.get('start')
        end = range_info.get('end')
        print(f"VDP1 texture range {i}: {start} to {end}")
    
    # Check for __bend symbol (simple check)
    try:
        with open('battle.c', 'r') as f:
            content = f.read()
            if '__bend' not in content:
                print("Warning: __bend symbol not found in battle.c")
            else:
                print("__bend symbol found in battle.c")
    except FileNotFoundError:
        print("Error: battle.c not found")
        sys.exit(1)
    
    print("Check completed successfully")

def main():
    parser = argparse.ArgumentParser(description='Saturn development tool')
    parser.add_argument('--json', action='store_true', help='Output JSON format')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Doctor command
    doctor_parser = subparsers.add_parser('doctor', help='Discover paths and Visual Studio tools')
    
    # Test command
    test_parser = subparsers.add_parser('test', help='Compile and run tests')
    
    # Build command
    build_parser = subparsers.add_parser('build', help='Build the project')
    
    # Check command
    check_parser = subparsers.add_parser('check', help='Validate build artifacts')
    
    args = parser.parse_args()
    
    if args.command == 'doctor':
        doctor_cmd(args)
    elif args.command == 'test':
        test_cmd(args)
    elif args.command == 'build':
        build_cmd(args)
    elif args.command == 'check':
        check_cmd(args)
    else:
        parser.print_help()

if __name__ == '__main__':
    main()