import time 
import datetime
from flask import Blueprint, request, jsonify
import subprocess 
import os
import json 
from . import mome_delegate_utils 

mome_delegate_bp = Blueprint("mome_delegate", __name__, url_prefix = "")

    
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
        allowed_commands=payload.get("allowed_commands"),
        images=payload.get("images"),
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
        allowed_commands=payload.get("allowed_commands"),
    )
    complete = datetime.datetime.now()

    return jsonify({
        **res,
        "runtime": str(complete - start_time),
        "started_at": start_time.isoformat(),
        "completed_at": complete.isoformat(),
    }), 200


@mome_delegate_bp.post('/mome_delegate/run/propose_data_structure')
def propose_data_structure_entry_point():
    """Run an agent in a temporary sandboxed folder with read access to provided file paths,
    returning the produced JSON data structure and final answer before cleaning up the tmp folder.
    """
    payload = request.get_json(force=True)
    file_paths = payload.get("file_paths", [])
    user_prompt = payload.get("user_prompt", "")
    context_text = payload.get("context", "")

    start_time = datetime.datetime.now()
    res = mome_delegate_utils.run_tmp_data_structure_workflow(
        file_paths=file_paths,
        user_prompt=user_prompt,
        context_text=context_text,
        additional_read_folders=payload.get("additional_read_folders", []),
        accept_edits=payload.get("accept_edits", "accept-edits"),
        silent=payload.get("silent", True),
        sandbox=payload.get("sandbox", "--sandbox"),
        output_filename=payload.get("output_filename", "proposed_data_structure.json"),
    )
    complete = datetime.datetime.now()

    return jsonify({
        **res,
        "runtime": str(complete - start_time),
        "started_at": start_time.isoformat(),
        "completed_at": complete.isoformat(),
    }), 200


@mome_delegate_bp.post('/mome_delegate/run/concept_test')
def concept_test_entry_point():
    """Run a minimalist Python concept test via coding agent and return the report, script_code, test_files + final answer."""
    payload = request.get_json(force=True)
    user_prompt = payload.get("user_prompt", "")
    context_text = payload.get("context", "")
    file_paths = payload.get("file_paths", [])
    target_folder = payload.get("target_folder")

    start_time = datetime.datetime.now()
    res = mome_delegate_utils.run_concept_test_workflow(
        user_prompt=user_prompt,
        context_text=context_text,
        file_paths=file_paths,
        target_folder=target_folder,
        additional_read_folders=payload.get("additional_read_folders", []),
        additional_write_folders=payload.get("additional_write_folders", []),
        accept_edits=payload.get("accept_edits", "accept-edits"),
        silent=payload.get("silent", True),
        sandbox=payload.get("sandbox", "--sandbox"),
        report_filename=payload.get("report_filename", "concept_test_report.md"),
        script_filename=payload.get("script_filename", "concept_test.py"),
        allowed_commands=payload.get("allowed_commands"),
    )
    complete = datetime.datetime.now()

    return jsonify({
        **res,
        "runtime": str(complete - start_time),
        "started_at": start_time.isoformat(),
        "completed_at": complete.isoformat(),
    }), 200


@mome_delegate_bp.post('/mome_delegate/run/sub_html_component')
def sub_html_component_entry_point():
    """Run an agent in a temporary sandboxed folder to create or update a parameterized
    sub-HTML slide component, returning the collected component code and parameter schema
    before cleaning up the temporary folder.
    """
    payload = request.get_json(force=True)
    user_prompt = payload.get("user_prompt", "") or payload.get("prompt", "")
    title = payload.get("title", "")
    existing_component = payload.get("existing_component")
    rect_context = payload.get("rect_context")
    context_text = payload.get("context", "")
    file_paths = payload.get("file_paths", [])

    start_time = datetime.datetime.now()
    res = mome_delegate_utils.run_sub_html_component_workflow(
        user_prompt=user_prompt,
        title=title,
        existing_component=existing_component,
        rect_context=rect_context,
        context_text=context_text,
        file_paths=file_paths,
        additional_read_folders=payload.get("additional_read_folders", []),
        accept_edits=payload.get("accept_edits", "accept-edits"),
        silent=payload.get("silent", True),
        sandbox=payload.get("sandbox", "--sandbox"),
        output_filename=payload.get("output_filename", "component_spec.json"),
        code_filename=payload.get("code_filename", "component.html"),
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
