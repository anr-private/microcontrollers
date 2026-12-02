# file_system_utils.py
#
# Utils for accessing info about the file system.
# LINEMARKER=FSUT

import os
import errno

from lib1.utils import format_number_with_commas
from lib1.file_utils import makedirs, find_extant_parent_dir

# Error messages (base strings)
FSUT_FAILED_TO_FIND_EXTANT_DIRECTORY = "FAILED TO FIND EXTANT DIRECTORY"

def _calculate_filesystem_space(statvfs_values: tuple[int,...]) -> tuple[int, int]:
    # WAS calculate_flash_space
    # Given the 10-tuple returned by os.statvfs().
    # Returns two values: total_space and free_space (in bytes)
    # On Linux, both block_size and fragment_size are almost always 4096.
    # On a Raspberry Pi Pico (MicroPython), both are almost always either
    # 512 or 4096 (depending on how the LittleFS/FAT partition was formatted).
    # On Pico 2 W 2026-11-01:
    #     import os
    #     print(os.statvfs("/"))
    #     (4096, 4096, 640, 603, 603, 0, 0, 0, 0, 255)
    # So this PICO reports 640 x 4096 = 2,621,440 bytes total and
    # 603 x 4096 = 2,469,888 bytes free.

    # Block size
    ###block_size = statvfs_values[0]
    # Fragment size
    fragment_size = statvfs_values[1]
    # Total number of blocks
    total_blocks = statvfs_values[2]
    # Number of free blocks available to unprivileged user
    #free_blocks = statvfs_values[3]
    avail_blocks = statvfs_values[4]

    # Calculate total and free space in bytes
    total_space = fragment_size * total_blocks
    free_space = fragment_size * avail_blocks

    return total_space, free_space

#########
#@@@@@@@@@@@@@@@@@@@@@@@@@
def get_filesystem_space(dir_path: str) -> tuple[int,int]:
    # Get filesystem statistics for the specified directory
    # Actually, for its top-most parent directory:
    # the same info is returned if dir_path=="/home/abc" and "/"
    # if home/abc is actually located on '/'.
    # This works on both Pico and CPython/linux, mac.
    # (Does not work on Windoze but so what).
    # Returns tuple (number of bytes):
    #   (total space on device, currently-available free space)
    #print(f"FSUT$56 Using 'real' filespace info")
    # os.statvfs(...) returns a tuple:
    #  [0] f_bsize: File system block size Linux: 4096  Pico: 4096 (or 512)
    #  [1] f_frsize: Fragment size  Usu same as f_bsize
    #  [2] f_blocks: Size of the filesystem in f_frsize units
    #  [3] f_bfree: Number of free blocks
    #  [4] f_bavail: Number of free blocks for unprivileged users
    #  [5] f_files: Number of inodes (often returns 0 on embedded flash filesystems)
    #  [6] f_ffree: Number of free inodes (often returns 0)
    #  [7] f_favail: Number of free inodes for unprivileged users (often returns 0)
    #  [8] f_flag: Mount flags
    #  [9] f_namemax: Maximum filename length
    # See test_file_system_utils.py for more details.

    extant_parent_dir = find_extant_parent_dir(dir_path)
    if not extant_parent_dir:
        m = f"FSUT$72 get_filesystem_space: {FSUT_FAILED_TO_FIND_EXTANT_DIRECTORY} for {dir_path=!r}"
        print(m)
        raise ValueError(m)

    statvfs_values = os.statvfs(dir_path)

    total_space, free_space = _calculate_filesystem_space(statvfs_values)

    return total_space, free_space

def get_actual_current_freespace(dir_path: str) -> int:
    # Returns the true file freespace. 2M on Pico, 1.x Tb on Linux
    extant_parent_dir = find_extant_parent_dir(dir_path)
    if not extant_parent_dir:
        m = f"FSUT$86 get_actual_current_freespace: {FSUT_FAILED_TO_FIND_EXTANT_DIRECTORY} for {dir_path=!r}"
        print(m)
        raise ValueError(m)
    _total_space, current_freespace = get_filesystem_space(extant_parent_dir)
    return current_freespace


def convert_fs_space_to_string(fs_space: int) -> str:
    # Convert to KB and MB for easier reading
    KB = 1024
    MB = 1024 * KB

    # Total space ex:  868,352 bytes, 848.00 KB, 0.83 MB
    # Free space ex:   507,904 bytes, 496.00 KB, 0.48 MB
    bytes_stg = f"{fs_space:,}"
    kb_stg = format_number_with_commas(fs_space/KB, 2)
    mb_stg = format_number_with_commas(fs_space/MB, 2)
    #return f"{fs_space:,} bytes, {(fs_space/KB):,.2f} KB, {(fs_space/MB):.2f} MB"
    return f"{bytes_stg} bytes, {kb_stg} KB, {mb_stg} MB"

def get_fs_space_string(dir_path: str, sep:str="") -> str:
    total_space, free_space = get_filesystem_space(dir_path)
    total_space_stg = convert_fs_space_to_string(total_space)
    free_space_stg = convert_fs_space_to_string(free_space)
    return f"TOTAL SPACE {total_space_stg}   {sep}FREE SPACE {free_space_stg}"




# Example usage on Pico 2 (e.g., /flash or /sd)
# p = "/sd/logs/2026/11"
# print(find_extant_dir(p))  # '/sd/' (assuming /sd is mounted, /sd/logs is not)
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

"""
• No os.path or pathlib: Standard MicroPython builds omit pathlib to save
 flash space on microcontrollers (like the RP2350 on the Pico 2), so manual 
string splitting with .rfind("/") is faster and uses less RAM.
• No stat module constants: The stat module isn't always included in minimal 
, so using the raw hex bitmask 0x4000 avoids extra imports while still
 distinguishing directories from files.
• Relative Paths: If you pass a relative path like "logs/2026", the loop checks
 "logs/2026", then "logs", and finally falls back to "." (
the current working directory, usually "/" on boot).

"""


"""
def junk(): # OLD COPY
  for part in parts:
    if not part or part == ".":
      continue

    if current == "" or current == "/":
      current += part
    else:
      current += "/" + part

    try:
      os.mkdir(current)
    except OSError as e:
      # Ignore error only if it already exists AND is a directory
      if e.errno == errno.EEXIST and exist_ok:
        if not (os.stat(current) & 0x4000):
          raise  # Re-raise if a regular file blocks the path
      else:
        raise
"""

# Example usage
#@@@@@@@@@@@@@@@@@makedirs("/sd/logs/2026/11")









###
