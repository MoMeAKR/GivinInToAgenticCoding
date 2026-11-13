import time 
import datetime
from flask import Blueprint, request, jsonify
import subprocess 
import os
import json 
from . import mome_delegate_utils 

mome_delegate_bp = Blueprint("mome_delegate", __name__, url_prefix = "")

#
#def trigger(instruction,
#            accept_edits,
#            target_folder,
#            additional_read_folders,
#            additional_write_folders,
#            silent = True, 
#            sandbox = "--sandbox"):
#
#
#    """
#    Triggers coding agent in a given folder with optional read and write access to other folders 
#
#
#    """
#
#
#    params= dict(toolPermission = "proceed-in-sandbox", 
#                 permissions = dict(allow = [str("read_file({})".format(arf)) for arf in additional_read_folders] + [str("read_file({})".format(awf)) for awf in additional_write_folders],
#                                    deny = [str('write_file({})'.format(arf)) for arf in additional_read_folders] + ["read_url(*)", "execute_url(*)"]))
#
#    silent_flag = '-i'
#    if silent: 
#        silent_flag = '-p'
#
#    result = subprocess.run([
#        "agy", 
#        silent_flag, instruction, 
#        sandbox,
#        "--mode",  accept_edits, 
#        "--settings", str(json.dumps(params))
#        ], cwd = target_folder, text = True, capture_output = True) 
#
#
#    print('---- Results ----') 
#    print(result.stdout) 
#    return result.stdout
    
@mome_delegate_bp.post('/mome_delegate/run/trigger')
def trigger_entry_point(): 
    """
    Entry point to trigger coding agent in a sandboxed folder, with potential read/write access to additional folders
    Payload contains: 
    * instruction (str) 
    * accept-edits: str flag 
    * target_folder: mandatory path (str) 
    * additional_read_folders: list 
    * additional_write_folders: list 
    * silent: bool, False implies interactive mode 
    
    Returns payload with: 

    * results: str (process output) 
    * runtime: isoformat (time elapsed)
    * started_at: (isoformat) 
    * completed_at: (isoformat) 

    

    """

    payload = request.get_json(force = True)
    instruction = payload.get("instruction", "Instructions are in the folder") 
    accept_edits = payload.get("accept_edits", "accept-edits") 
    target_folder = payload.get("target_folder", ) 
    additional_read_folders = payload.get("additional_read_folders", []) 
    additional_write_folders = payload.get("additional_write_folders", []) 
    silent = payload.get("silent", True)
    sandbox = payload.get("sandbox", "--sandbox")

    if target_folder is None:
        return jsonify({"error": "Target folder is required"}), 400

    start_time = datetime.datetime.now()
    results = mome_delegate_utils.trigger(
        instruction,
        accept_edits,
        target_folder,
        additional_read_folders,
        additional_write_folders,
        silent,
        sandbox,
    )

    complete = datetime.datetime.now()

    return jsonify({'results': results,
                    'runtime': str(complete - start_time),
                    "started_at": start_time.isoformat(),
                    "completed_at": complete.isoformat()}), 200


@mome_delegate_bp.post('/mome_delegate/run/skill')
def trigger_skill_entry_point():
    """Entry point to trigger a dedicated skill workflow (visualization, python_construction, frontend_construction)."""
    payload = request.get_json(force=True)
    skill = payload.get("skill")
    target_folder = payload.get("target_folder")
    context_text = payload.get("context", "")

    if not skill:
        return jsonify({"error": "skill is required"}), 400
    if not target_folder:
        return jsonify({"error": "target_folder is required"}), 400

    start_time = datetime.datetime.now()
    res = mome_delegate_utils.run_skill_workflow(
        skill_key=skill,
        context_text=context_text,
        target_folder=target_folder,
        additional_read_folders=payload.get("additional_read_folders", []),
        additional_write_folders=payload.get("additional_write_folders", []),
        accept_edits=payload.get("accept_edits", "accept-edits"),
        silent=payload.get("silent", True),
        sandbox=payload.get("sandbox", "--sandbox"),
        directives=payload.get("directives"),
    )
    complete = datetime.datetime.now()

    return jsonify({
        **res,
        "runtime": str(complete - start_time),
        "started_at": start_time.isoformat(),
        "completed_at": complete.isoformat(),
    }), 200





if __name__ == "__main__": 
    trigger("Create a new file with a haiku", "accept-edits", "/Users/mehdimounsif/Codes/Tests/misc/workflow_misc", ["/Users/mehdimounsif/Codes/Tests/misc/where_info"], []) 
    #trigger("build the requested simulation", "accept-edits", "/Users/mehdimounsif/Codes/Tests/misc/workflow_misc", ["/Users/mehdimounsif/Codes/Tests/misc/where_info"], []) 


#--sandbox --mode accept-edits --settings '{"toolPermission": "proceed-in-sandbox", "permissions": {
#
#
#        "deny": ["read_file(/Users/mehdimounsif/Codes/Tests/misc/where_info/)",
#        "write_file(/Users/mehdimounsif/Codes/Tests/misc/where_info/)",
#                 "real_url(*)",
#                 "execute_url(*)"]
#}
#}'
#Applied a retro CRT arcade / phosphor radar style across the app:
