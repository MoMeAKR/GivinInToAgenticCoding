import os 
import shutil
import json
import subprocess



def trigger(instruction,
            accept_edits,
            target_folder,
            additional_read_folders=None,
            additional_write_folders=None,
            silent = True, 
            sandbox = "--sandbox"):


    """
    Triggers coding agent in a given folder with optional read and write access to other folders 


    """
    additional_read_folders = additional_read_folders or []
    additional_write_folders = additional_write_folders or []


    params= dict(toolPermission = "proceed-in-sandbox", 
                 permissions = dict(allow = [str("read_file({})".format(arf)) for arf in additional_read_folders] + [str("read_file({})".format(awf)) for awf in additional_write_folders],
                                    deny = [str('write_file({})'.format(arf)) for arf in additional_read_folders] + ["read_url(*)", "execute_url(*)"]))

    silent_flag = '-i'
    if silent: 
        silent_flag = '-p'

    agy_path = shutil.which("agy") 
    if agy_path is None: 
        agy_path = os.path.join(os.path.expanduser('~'), ".local", "bin", "agy")

    result = subprocess.run([
        agy_path,
        silent_flag, instruction, 
        sandbox,
        "--mode",  accept_edits, 
        "--settings", str(json.dumps(params))
        ], cwd = target_folder, text = True, capture_output = True) 


    print('---- Results ----') 
    print(result.stdout) 
    return result.stdout

