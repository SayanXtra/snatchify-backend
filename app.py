from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import yt_dlp
import os
import sys
import logging

# --- Basic Setup ---
app = Flask(__name__)
CORS(app) # This allows our website (on GitHub) to talk to this server (on Render)

# --- Configure Logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Folder for Downloads ---
# On a web server, we download files to a temporary folder.
DOWNLOAD_DIR = os.path.join(os.getcwd(), 'downloads')
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

# --- The Main API Endpoint ---
@app.route('/api/download', methods=['POST'])
def download_media_route():
    # Get the data (URL and mode) sent from the website
    data = request.get_json()
    url = data.get('url')
    mode = data.get('mode')

    if not url:
        return jsonify({'success': False, 'error': 'URL is missing.'}), 400

    logging.info(f"Received request for URL: {url} in mode: {mode}")

    try:
        # --- yt-dlp Options ---
        common_opts = {
            # Save files with a unique ID to avoid name clashes
            'outtmpl': os.path.join(DOWNLOAD_DIR, '%(id)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'no_color': True,
        }

        if mode == 'video':
            ydl_opts = {
                **common_opts,
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                'merge_output_format': 'mp4',
            }
        else:  # Audio mode
            ydl_opts = {
                **common_opts,
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            }

        # --- Download Logic ---
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            # Get the filename yt-dlp created
            filename = ydl.prepare_filename(info)
            # The postprocessor for audio changes the extension to mp3
            if mode == 'audio':
                filename = os.path.splitext(filename)[0] + '.mp3'
            
            base_filename = os.path.basename(filename)
            logging.info(f"Successfully downloaded and processed file: {base_filename}")
            
            # --- Create a link for the user to download the file ---
            # The link will be something like: https://your-app-name.onrender.com/downloads/file.mp4
            download_url = f"/downloads/{base_filename}"

            return jsonify({
                'success': True, 
                'message': f"'{info.get('title', 'media')}' is ready!",
                'download_url': download_url
            })

    except Exception as e:
        logging.error(f"An error occurred: {str(e)}")
        # In case of an error, provide a meaningful message
        error_message = str(e)
        if "Unsupported URL" in error_message:
            error_message = "This website or URL is not supported."
        elif "Private video" in error_message:
            error_message = "This video is private and cannot be downloaded."

        return jsonify({'success': False, 'error': error_message}), 500

# --- Route to let users download the files from our server ---
@app.route('/downloads/<path:filename>')
def serve_download(filename):
    return send_from_directory(DOWNLOAD_DIR, filename, as_attachment=True)


# This part is just for testing on our own computer
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)