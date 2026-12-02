# file_utils.py
#
# LINEMARKER=FUTL

import os
import errno

# no 'stat' in micropython
try: import stat
except ImportError: pass

try: from typing import Callable, Any
except ImportError: pass

# Which 'list dir' method is available
try:
    # micropython
    _ = os.ilistdir   # type: ignore
    use_os_ilistdir = True
except AttributeError:
    # 'real' Python3
    use_os_ilistdir = False

# how to support remove_subdir()
try:
    import shutil
    SHUTIL_IS_AVAILABLE = True
except ImportError:
    SHUTIL_IS_AVAILABLE = False

# NOT USED YET
# Logging functions; our parent class sets using _set_logger()
#log:   Any = None
#logrt: Any = None
#logi:  Any = None


def filter_dir_contents(dir_path:str, file_filter:Any) -> \
                                        list[tuple[str, str, int, Any]]:
    # Filter the filenames in a directory.
    # Returns a collection of tuples:
    #   (fname, ftype, fsize, result-value)
    # Where
    #  fname is the filename (incl extension, but no path info)
    #    (it is the dir name if ftype is 'd')
    #  ftype is 'd', 'f', '?'
    #  fsize is an int value, size in bytes
    #  result-value is the result of the file_filter() function
    #    called like this:
    #      file_filter(fname, ftype, fsize)
    #    Usually an int (file extension DDD from mws_log.DDD?)
    # If the file_filter returns None, the fname (and its info)
    # is dropped and not included in the result collection.
    # The result-value allows the file_filter() function to 
    # add info to the tuples that are returned in the collection.
    #
    # **NOTE** If the filter returns False, the file info is
    # INCLUDED!!  This allows the extra info 'result-value'
    # to be provided as True or False.
    # The file_filter MUST RETURN None to exclude the item.
    #
    # Details: the file_filter is a function:
    #   file_filter: Callable[ [ftype:str, ftype:str, int:fsize], Any ]
    #   file_filter(fname:str, fsize:int) -> bool
    # Sample call made by this filter_dir_contents function:
    #    selected = file_filter("some-filename', 'f', 123) 
    # It is asking: do you want this file? Its name is 'some-filename',
    # it's a file, and its size is 123 bytes.
    # Returns None to say 'drop this item' else returns a value:Any
    # that is added to the result tuple for the item.
    # The list of such tuples is returned by filter_dir_contents().

    dir_contents = list_dir_contents(dir_path)

    #print(f"FUTL$75 dir_contents={dir_contents}")

    selected_items = []

    for item in dir_contents:
        (fname, ftype, fsize) = item
        #print(f"FUTL$81  {fname=}  {ftype=}  {fsize=} ")

        ok: Any = file_filter(fname, ftype, fsize)

        #print(f"FUTL$85 filter_dir_contents {ok=}  {fname=}  {ftype=}  {fsize=} ")

        if ok is not None:
            selected_items.append( (fname, ftype, fsize, ok) )

    #print(f"FUTL$90  {selected_items=}  {dir_path=} ")
    return  selected_items


def list_dir_contents(dir_path: str) -> list[ tuple[str, str, int]]:
    # Returns dir contents as tuples (in no particular order):
    #   (fname, ftype, fsize)
    # fname is filename (no path info)
    # ftype is 'd' for a dir, 'f' for a file,
    # 'L' sym-link  'F' fifo  'S' socket  'B' block dev  'C' char dev      
    # Possiblty '?' if otherwise
    if use_os_ilistdir: return list_dir_micropython(dir_path)
    return list_dir_python(dir_path)


def list_dir_python(dir_path: str) -> list[ tuple[str, str, int]]:
    """ CPython """
    results: list[ tuple[str, str, int]] = []
    try:
        with os.scandir(dir_path) as entries:
            for entry in entries:
                #fpath = entry.path
                item_name = entry.name
                item_stat = entry.stat(follow_symlinks=False)
                item_mode = item_stat.st_mode
                file_size = item_stat.st_size
                if entry.is_symlink():  # must be tested before is_dir,is_file
                    item_type = "L"
                elif entry.is_dir():
                    item_type = "d"
                elif entry.is_file():
                    item_type = "f"
                elif stat.S_ISFIFO(item_mode):
                    item_type = 'F'
                elif stat.S_ISSOCK(item_mode):
                    item_type = 'S'
                elif stat.S_ISBLK(item_mode):
                    item_type = 'B'
                elif stat.S_ISCHR(item_mode):
                    item_type = 'C'
                else:
                    item_type = "?"
                results.append( (item_name, item_type, file_size) )
    except Exception as ex:
        print(f"FUTL$134 FAILED TO LISTDIR '{dir_path}'  ex={ex} {str(ex)}")
        raise RuntimeError(f"list_dir_python FAILED. EX={ex} {str(ex)}")
    return results


def list_dir_micropython(dir_path: str) -> list[ tuple[str, str, int]]:
    results: list[ tuple[str, str, int]] = []
    try:
        for entry in os.ilistdir(dir_path):   # type: ignore[attr-defined]
            fname = entry[0] # may be the dir name
            entry_type = entry[1]
            # inode = entry[2]
    
            fsize = 0
            if len(entry) >= 4:
                fsize = entry[3]
    
            if entry_type == 0x8000:
                ftype = "f"
                ###print(f"FUTL$153 File: {fname}")
            elif entry_type == 0x4000:
                ftype = "d"
                ###print(f"FUTL$156 Directory: {fname}")
            else:
                ftype = "?"
    
            results.append ( (fname, ftype, fsize) )
    except Exception as ex:
        m = f"list_dir_micropython FAILED TO LISTDIR '{dir_path}'  ex={ex} {str(ex)}"
        print(f"FUTL$163 {m}")
        raise RuntimeError(m)

    return results


def is_extant_path(path: str) -> bool:
    # True if the file or directory exists. 
    try:
        os.stat(path)
        return True
    except OSError:
        return False
does_path_exist = is_extant_path #@@@@@@@@@ TODO remove


def is_extant_directory(dir_path: str) -> bool:
    # Check dir_path to see if it contains a path of a directory
    # and if that directory currently exists.
    # Return True if so else False if non-existant, bad path, etc.
    try:
        mode = os.stat(dir_path)[0]
    except OSError:
        return False
    # OCTAL VERSION: return (mode & 0o170000) == 0o040000
    return (mode & 0xF000) == 0x4000






def find_extant_parent_dir(path: str) -> str:
    # Given a path of a directory, find the first dir at that
    # directory or its parents that actually exists.
    # Ex:  /tmp/subdir/nosuch/  -> /tmp/subdir  # nosuch/ does not exist
    #      /tmp/subdir/nosuch   -> /tmp     # if subdir does not existt
    #      /some/dir/xyz/       -> "/"      # if /some does not exist
    # If path is "" or "/", return False-y str (ie "")
    
    # Normalize trailing slashes (keep "/" intact if root)
    if path != "/":
        path = path.rstrip("/")

    while path:
        try:
            # 0x4000 is the bitmask for a directory (stat.S_IFDIR)
            if os.stat(path)[0] & 0x4000:
                return "/" if path == "/" else path + "/"
        except OSError:
            # Path does not exist
            pass

        # should never happen: '/' should always exist
        if path == "/":
            break

        # Walk up one directory level
        idx = path.rfind("/")
        if idx == -1:
            # Relative path reached current working directory
            path = "."
        elif idx == 0:
            # Reached root directory
            path = "/"
        else:
            path = path[:idx]
    # Fail: cannot find an extant parent directory
    return ""

""" ########@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ REMOVE BELOW

  # Normalize trailing slashes (keep "/" intact if root)
  if path != "/":
    path = path.rstrip("/")

  while path:
    try:
      # 0x4000 is the bitmask for a directory (stat.S_IFDIR)
      if os.stat(path)[0] & 0x4000:
        return "/" if path == "/" else path + "/"
    except OSError:
      # Path does not exist
      pass

    if path == "/":
      break

    # Walk up one directory level
    idx = path.rfind("/")
    if idx == -1:
      # Relative path reached current working directory
      path = "."
    elif idx == 0:
      # Reached root directory
      path = "/"
    else:
      path = path[:idx]
  return ""

################ """





def makedirs(path, exist_ok=True):
    # Normalize trailing slashes while preserving root "/"
    # Strip a trailing slash
    if path != "/":
        path = path.rstrip("/")
    # Ignore attempts to create '/' (or '')
    if not path or path == "/":
        return

    parts = path.split("/")
    # Start from root "/" if absolute, or empty string if relative
    current = "/" if path.startswith("/") else ""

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
                mode = os.stat(current)[0]
                if not (mode & 0xF000) == 0x4000:
                    raise  # Re-raise if a regular file blocks the path
            else:
                raise


def remove_subdir(path: str) -> None:
    if SHUTIL_IS_AVAILABLE:
        remove_subdir_py3(path)
    else:
        remove_subdir_micropython(path)

def remove_subdir_py3(path: str) -> None:
    # Python3 version
    try:
        shutil.rmtree(path)
    except FileNotFoundError as ex:
        pass
    except Exception as ex:
        print(f"FUTL$316 CANNOT REMOVE SUBDIR '{path}'  ex={ex}  {str(ex)}")

def remove_subdir_micropython(path: str) -> None:
    # Micropython version
    # Check if path is a file or directory
    try:
        # Get list of items in the directory
        for entry in os.ilistdir(path):    # type: ignore[attr-defined]
            name, item_type = entry[0], entry[1]
            full_path = f"{path}/{name}"
            
            if item_type == 0x8000: # It's a file
                os.remove(full_path)
            elif item_type == 0x4000: # It's a directory
                remove_subdir_micropython(full_path) # Recurse into subdirectory
        
        # Finally, remove the now-empty directory
        os.rmdir(path)
    except OSError as ex:
        if ex.errno == errno.ENOENT:  # errno.ENOENT is 2
            pass # file not found
        else:
            # Handle cases where the path doesn't exist or permissions fail
            print("FUTL$339 Failed to remove:", path)

def remove_file(fpath: str) -> bool:
    #print(f"FUTL$342 Remove file '{fpath}'")
    try:
        os.remove(fpath)
        return True
    except OSError as ex:
        m = f"FUTL$347 remove_file '{fpath}' FAILED. OSError={ex} {str(ex)}"
        print(m)
        m = f"FUTL$349 remove_file '{fpath}' FAILED. errno={ex.errno}"
        print(m)
    except Exception as ex:
        m = f"FUTL$352 remove_file '{fpath}' FAILED. EX={ex} {str(ex)}"
        print(m)
    return False


###
