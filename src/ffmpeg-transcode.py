#!/usr/bin/env python3

import asyncio
import os
import argparse
import sys

def read_file_size(path: str) -> int | None:
    try:
        size = os.path.getsize(path)
        return size
    except FileNotFoundError:
        print(f"File name: {path} could not be found.")
    except Exception as e:
        print(f"An error occured:", e)

    return None

# asynchronous transcode wrapper for ffmpeg
async def transcode(file_path: str, output_file_name: str) -> bool:
    file_extensions = [".MOV", ".mov", ".mp4", ".MP4"]

    if not file_path:
        raise FileNotFoundError(f"File {file_path} could not be found.")

    if file_path.endswith(tuple(file_extensions)) is False:
        raise TypeError(f"Wrong file type, please use the correct file extensions.")

    try:
        # the await keyword here makes sure the code below doesnt run before our process is finished
        process = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-y",
            "-i",
            file_path,
            "-c:v",
            "dnxhd",
            "-profile:v",
            "dnxhr_lb",
            "-c:a",
            "pcm_s16le",
            f"{output_file_name}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        # we get our outputs with the communicate() function
        _, stderr = await process.communicate()

        if process.returncode != 0:
            print("An error occured, return code non-zero.")
            print(stderr.decode())
            return False

        # ffmpeg writes to stderr, so in case of success stdout is empty (falsy in python)
        # so we just simply return true, as the execution was succesfull
        return True

    except KeyboardInterrupt:
        raise KeyboardInterrupt

    except Exception as e:
        print("Unkown error occured:", e)
        return False


async def print_progress() -> None:
    progress = 0
    try:
        while True:
            print(f"\rTranscoding... {progress} seconds elapsed.", end="", flush=True) # changes the second in the same line
            progress += 1
            await asyncio.sleep(1)
    # when our transcode is succesfull, we will cancel the progress function. we catch the exception so our program doesnt stop
    except asyncio.CancelledError:
        pass


async def main():
    # defining parser
    parser = argparse.ArgumentParser(
        prog="ffmpeg transcoder to FOSS codecs",
        usage="pass in a video file that uses a propriatery codec, and the program will convert it into a FOSS verison for linux compatibility"
    )

    # adding parser arguments
    parser.add_argument("-i", "--input_file_path", help="give in the file path", required=True)
    parser.add_argument("-o", "--output_file_path", help="give in the file output path", required=True)

    # we check whether the user provided argument, if not show the help page. this must be done before the parsing
    if len(sys.argv) == 1:
        parser.print_help()
        return

    # parse the arguments
    args = parser.parse_args() 

    file_size = read_file_size(args.input_file_path)

    if file_size is None:
        return
    
    print(f"The file {args.input_file_path} is of size {file_size} bytes")

    # create the progress process asynchronously
    progress = asyncio.create_task(print_progress())

    try:
        success = await transcode(args.input_file_path, args.output_file_path)
    except KeyboardInterrupt:
        return 
    finally:
        progress.cancel()
        await asyncio.gather(progress) # after cancelling, we have to gather the function

    if success:
        print("Succesfull! Transcoding finished.")
    else:
        print("Transcoding failed.")


if __name__ == "__main__":
    asyncio.run(main())
