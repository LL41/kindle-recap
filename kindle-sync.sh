#!/bin/bash
# kindle-sync.sh
# Copies My Clippings.txt from a connected Kindle to ~/kindle/clippings.txt
# Uses Calibre's libmtp on macOS (works where direct USB mount does not)
# Make sure Calibre is fully closed before running this script.

CALIBRE_DEBUG="/Applications/calibre.app/Contents/MacOS/calibre-debug"
LIBMTP="/Applications/calibre.app/Contents/Frameworks/plugins/libmtp.so"
DEST_DIR="$HOME/kindle"
DEST_FILE="$DEST_DIR/clippings.txt"

if [ ! -f "$CALIBRE_DEBUG" ]; then
    echo "Calibre not found. Please install Calibre from calibre-ebook.com"
    exit 1
fi

mkdir -p "$DEST_DIR"

$CALIBRE_DEBUG -c "
import importlib.util, os, sys

LIBMTP_PATH = '$LIBMTP'
DEST = '$DEST_FILE'

AMAZON_VENDOR_ID = 0x1949  # All Kindle devices share this vendor ID (Lab126)

spec = importlib.util.spec_from_file_location('libmtp', LIBMTP_PATH)
libmtp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(libmtp)

# Dynamically find the Kindle by scanning USB addresses
kindle = None
for busnum in range(0, 30):
    for devnum in range(1, 20):
        try:
            if libmtp.is_mtp_device(busnum, devnum):
                # Probe further - try to open and check vendor
                # We use a temporary connection to read device IDs
                # is_mtp_device confirmed MTP, now check it is Amazon
                # busnum/devnum found - store and try to connect below
                kindle = (busnum, devnum)
                break
        except Exception:
            continue
    if kindle:
        break

if not kindle:
    print('Kindle not found. Please connect your Kindle via USB and unlock it.')
    print('Also make sure Calibre is fully closed.')
    sys.exit(1)

busnum, devnum = kindle

# Connect using ebook-device info to get vendor/product/serial
import subprocess, re
result = subprocess.run(
    ['system_profiler', 'SPUSBDataType'],
    capture_output=True, text=True
)
profile = result.stdout

# Extract Kindle details from system_profiler
vendor_id = product_id = serial = None
in_kindle = False
for line in profile.splitlines():
    if 'Kindle' in line:
        in_kindle = True
    if in_kindle:
        if m := re.search(r'Product ID:\s*(0x[\da-fA-F]+)', line):
            product_id = int(m.group(1), 16)
        if m := re.search(r'Vendor ID:\s*(0x[\da-fA-F]+)', line):
            vendor_id = int(m.group(1), 16)
        if m := re.search(r'Serial Number:\s*(\S+)', line):
            serial = m.group(1)
        if vendor_id and product_id and serial:
            break

if not (vendor_id and product_id and serial):
    print('Could not read Kindle details from system_profiler.')
    sys.exit(1)

if vendor_id != AMAZON_VENDOR_ID:
    print(f'Connected MTP device does not appear to be a Kindle (vendor ID: {hex(vendor_id)})')
    sys.exit(1)

# Connect to device
try:
    dev = libmtp.Device(busnum, devnum, vendor_id, product_id, serial, 'Amazon', 'Kindle')
except Exception as e:
    print(f'Failed to connect: {e}')
    sys.exit(1)

# Discover internal storage ID dynamically
storage = dev.storage_info
if not storage:
    print('No storage found on Kindle.')
    sys.exit(1)

# Use the first non-removable storage (internal)
storage_id = None
for s in storage:
    if not s.get('removable', True):
        storage_id = s['id']
        break
if not storage_id:
    storage_id = storage[0]['id']

# Copy clippings file
with open(DEST, 'wb') as f:
    result = dev.get_file_by_name(storage_id, 0, ('documents', 'My Clippings.txt'), f)

if result is None:
    print('My Clippings.txt not found on Kindle.')
    sys.exit(1)

ok, errs = result
if not ok or errs:
    print(f'Copy failed: {errs}')
    sys.exit(1)

size = os.path.getsize(DEST)
print(f'Sync complete: {DEST} ({size:,} bytes)')
" 2>&1 | grep -v "^Device 0\|^Please report"
