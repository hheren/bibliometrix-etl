from www.services import *


def get_data(input, database, df, reset_callback=None):
    """
    Handle the data upload and display process.
    
    Args:
        input: An object that provides user input methods.
        database: The name of the database.
        df: A DataFrame object to store the data.
        reset_callback: Function to call to reset analysis results (optional)
        
    Returns:
        A message indicating the status of the data upload.
    """
    file: list[FileInfo] | None = input.Dataset()
    
    if file is None:
        text = ui.h5("Please select a file to begin importing your data.")

    elif input.select() == "1A":
        ui.update_action_button("action_button_save", disabled=False)
        
        source = input.database()
        author = input.author()
        
        try:
            # Route every supported source through the ETL pipeline
            # (single entry point, mapping-dictionary driven, validated
            # output). Unsupported source/format pairs keep using the
            # legacy per-column formatting flow below.
            if all(is_supported(source, f["name"]) for f in file):
                frames = [
                    convert2df(
                        f["datapath"],
                        source,
                        file_type=os.path.splitext(f["name"])[1],
                    )
                    for f in file
                ]
                if len(frames) == 1:
                    data = frames[0]
                else:
                    # Recompute the SR key on the merged frame so the
                    # duplicate-suffix logic sees all records at once.
                    data = pd.concat(frames, ignore_index=True)
                    data = add_calculated_fields(data.drop(columns=["SR", "SR_FULL"], errors="ignore"))
                df.set(data)
                if reset_callback:
                    reset_callback()
                text = ui.p(
                    f"{database}'s file(s) standardized successfully by the ETL pipeline! "
                    f"{len(file)} file(s) processed and validated. "
                    f"The dataset contains {df.get().shape[0]} rows and {df.get().shape[1]} columns."
                )
            # Check if multiple files are selected
            elif len(file) > 1:
                # Process multiple files
                json = process_multiple_files(file, source, author)
                df.set(pd.read_json(StringIO(json)))
                # Reset all analysis results when new dataset is loaded
                if reset_callback:
                    reset_callback()
                text = ui.p(
                    f"{database}'s files uploaded and processed successfully! "
                    f"{len(file)} files have been processed and combined. "
                    f"The dataset contains {df.get().shape[0]} rows and {df.get().shape[1]} columns."
                )
            else:
                # Process single file (original logic)
                type = file[0]["name"]
                json = biblio_json(file[0]["datapath"], source, type, author)
                df.set(pd.read_json(StringIO(json)))
                # Reset all analysis results when new dataset is loaded
                if reset_callback:
                    reset_callback()
                
                if type.endswith(".zip"):
                    text = ui.p(
                        f"{database}'s ZIP archive uploaded and extracted successfully! "
                        f"Multiple files have been processed and combined. "
                        f"The dataset contains {df.get().shape[0]} rows and {df.get().shape[1]} columns."
                    )
                else:
                    text = ui.p(
                        f"{database}'s file uploaded successfully! You can now proceed to analyze your data. "
                        f"The dataset contains {df.get().shape[0]} rows and {df.get().shape[1]} columns."
                    )
        except Exception as e:
            text = ui.div(
                ui.h5("Error processing file(s):", style="color: red;"),
                ui.p(str(e), style="color: red;"),
                ui.p("Please check that your files are in the correct format and try again.", style="color: gray;")
            )

    elif input.select() == "1B":
        df.set(pd.read_excel(file[0]["datapath"]))
        # Reset all analysis results when new dataset is loaded
        if reset_callback:
            reset_callback()
        text = ui.p(
            f"{database}'s file uploaded successfully! You can now proceed to analyze your data. "
            f"The dataset contains {df.get().shape[0]} rows and {df.get().shape[1]} columns."
        )

    else:
        text = ""

    return text
