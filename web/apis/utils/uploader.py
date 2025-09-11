
import traceback
from web.apis.models.file_uploads import ProductImage
from web.apis.utils.helpers import validate_file_upload
from web.apis.utils.serializers import error_response
from web.extensions import db

import re
import hashlib
import cv2
import numpy as np
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import current_app, request
from os import makedirs, path, listdir

# Define a regular expression pattern for valid filenames (excluding illegal characters)
valid_filename_pattern = re.compile(r'^[a-zA-Z0-9_.]+$')

def clean_filename(filename):
    # Replace spaces with underscores and remove illegal characters
    cleaned_filename = re.sub(r'[^a-zA-Z0-9_.-]', '', filename)
    cleaned_filename = cleaned_filename.replace(' ', '_')
    cleaned_filename = cleaned_filename.replace('-', '_')
    return cleaned_filename


def uploader6(file, upload_subdir=None, dimensions=None):
    """
    Secure file upload handler with proper URL generation
    Args:
        file: File object to upload
        upload_subdir: Subdirectory within media root
        dimensions: Optional tuple (width, height) for image resizing
    Returns: (url, error) tuple
    """
    try:
        # Validate input
        if not file or not file.filename:
            return None, "No file selected"

        # Get configuration
        media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
        host_url = request.host_url.rstrip('/')
        
        # Create upload directory structure
        upload_rel_path = Path(upload_subdir.replace('\\', '/')) if upload_subdir else Path('products')
        upload_full_path = (media_root / upload_rel_path).resolve()
        upload_full_path.mkdir(parents=True, exist_ok=True)

        # Generate secure filename
        orig_filename = secure_filename(file.filename)
        name, ext = path.splitext(orig_filename)
        file_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)  # Reset file pointer

        # Create unique filename
        unique_name = f"{name[:50]}_{file_hash[:8]}{ext.lower()}"
        save_path = upload_full_path / unique_name

        # Check for existing file - FIXED THIS SECTION
        if save_path.exists():
            url_path = Path(current_app.config['MEDIA_LOCATION']) / upload_rel_path / unique_name
            clean_url = str(url_path).replace('\\', '/')
            clean_url = f"/{clean_url}".replace('//', '/')
            return f"{host_url}{clean_url}", None

        # Process and save file
        if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
            img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), -1)
            if img is None:
                raise ValueError("Invalid image file")
            
            # Resize if dimensions are provided, otherwise keep original size
            if dimensions:
                img = cv2.resize(img, dimensions)
            cv2.imwrite(str(save_path), img)
        else:  # Handle videos and other files
            file.save(str(save_path))

        # Generate clean URL
        url_path = Path(current_app.config['MEDIA_LOCATION']) / upload_rel_path / unique_name
        clean_url = str(url_path).replace('\\', '/')
        clean_url = f"/{clean_url}".replace('//', '/')
        return f"{host_url}{clean_url}", None

    except Exception as e:
        current_app.logger.error(f"Upload error: {str(e)}")
        return None, f"File upload failed: {str(e)}"

from web.apis.models.file_uploads import ProductImage
from web.apis.utils.helpers import validate_file_upload
from web.apis.utils.serializers import error_response
from web.extensions import db

import re
import hashlib
import cv2
import numpy as np
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import current_app, request
from os import makedirs, path, listdir

# Define a regular expression pattern for valid filenames (excluding illegal characters)
valid_filename_pattern = re.compile(r'^[a-zA-Z0-9_.]+$')

def clean_filename(filename):
    # Replace spaces with underscores and remove illegal characters
    cleaned_filename = re.sub(r'[^a-zA-Z0-9_.-]', '', filename)
    cleaned_filename = cleaned_filename.replace(' ', '_')
    cleaned_filename = cleaned_filename.replace('-', '_')
    return cleaned_filename


def uploader(file, upload_subdir=None, dimensions=None):
    """
    Secure file upload handler with proper URL generation
    Args:
        file: File object to upload
        upload_subdir: Subdirectory within media root
        dimensions: Optional tuple (width, height) for image resizing
    Returns: (url, error) tuple
    """
    try:
        # Validate input
        if not file or not file.filename:
            return None, "No file selected"

        # Get configuration
        media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
        host_url = request.host_url.rstrip('/')
        
        # Create upload directory structure
        upload_rel_path = Path(upload_subdir.replace('\\', '/')) if upload_subdir else Path('products')
        upload_full_path = (media_root / upload_rel_path).resolve()
        upload_full_path.mkdir(parents=True, exist_ok=True)

        # Generate secure filename
        orig_filename = secure_filename(file.filename)
        name, ext = path.splitext(orig_filename)
        file_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)  # Reset file pointer

        # Create unique filename
        unique_name = f"{name[:50]}_{file_hash[:8]}{ext.lower()}"
        save_path = upload_full_path / unique_name

        # Check for existing file
        if save_path.exists():
            url_path = Path(current_app.config['MEDIA_LOCATION']) / upload_rel_path / unique_name
            clean_url = str(url_path).replace('\\', '/')
            clean_url = f"/{clean_url}".replace('//', '/')
            return f"{host_url}{clean_url}", None

        # Process and save file
        if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
            img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), -1)
            if img is None:
                raise ValueError("Invalid image file")
            
            # Resize if dimensions are provided, otherwise keep original size
            if dimensions:
                img = cv2.resize(img, dimensions)
            cv2.imwrite(str(save_path), img)
        else:  # Handle videos and other files
            file.save(str(save_path))

        # Generate clean URL
        url_path = Path(current_app.config['MEDIA_LOCATION']) / upload_rel_path / unique_name
        clean_url = str(url_path).replace('\\', '/')
        clean_url = f"/{clean_url}".replace('//', '/')
        return f"{host_url}{clean_url}", None

    except Exception as e:
        current_app.logger.error(f"Upload error: {str(e)}")
        return None, f"File upload failed: {str(e)}"


def handle_product_media(product, media_info):
    """Professional media handling with proper session management"""
    if not media_info:
        return

    try:
        media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
        fs_upload_dir = media_root / 'products'
        fs_upload_dir.mkdir(parents=True, exist_ok=True)

        # Handle both file objects and existing media URLs
        media_items = media_info if isinstance(media_info, list) else [media_info]
        media_files = []
        existing_urls = []
        
        # Separate new files from existing URLs
        for item in media_items:
            if hasattr(item, 'filename') and item.filename:  # It's a file object
                media_files.append(item)
            elif isinstance(item, dict) and 'url' in item:  # Existing media URL
                existing_urls.append(item['url'])
            elif isinstance(item, str):  # Direct URL string
                existing_urls.append(item)
        
        # Process new files
        for idx, file in enumerate(media_files):
            if not validate_file_upload(file.filename):
                raise ValueError(f"Invalid file type: {file.filename}")

            file_url, error = uploader(file)
            if error:   
                raise ValueError(error)

            is_cover = (idx == 0 and not existing_urls)
            product_image = ProductImage(
                file_path=file_url,
                file_name=secure_filename(file.filename),
                original_name=file.filename,
                file_size=file.content_length,
                is_cover=is_cover
            )
            db.session.add(product_image)
            product.images.append(product_image)
        
        # Process existing URLs
        for url in existing_urls:
            # Create ProductImage for existing URL
            filename = url.split('/')[-1].split('?')[0]  # Extract filename from URL
            product_image = ProductImage(
                file_path=url,
                file_name=secure_filename(filename),
                original_name=filename,
                file_size=0,  # Unknown size
                is_cover=False  # Will be set later
            )
            db.session.add(product_image)
            product.images.append(product_image)
            
        # Set first image as cover if none exists
        if product.images and not any(img.is_cover for img in product.images):
            product.images[0].is_cover = True
            
    except Exception as e:
        traceback.print_exception(e)
        raise ValueError(f"Media processing failed: {str(e)}")
    

def handle_product_media_0(product, media_info):
    """Professional media handling with proper session management"""
    if not media_info:
        return

    try:
        media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
        fs_upload_dir = media_root / 'products'
        fs_upload_dir.mkdir(parents=True, exist_ok=True)

        media_files = media_info if isinstance(media_info, list) else [media_info]
        
        for idx, file in enumerate(media_files):
            if not validate_file_upload(file.filename):
                raise ValueError(f"Invalid file type: {file.filename}")

            file_url, error = uploader(file)
            if error:   
                raise ValueError(error)

            product_image = ProductImage(
                file_path=file_url,
                file_name=secure_filename(file.filename),
                original_name=file.filename,
                file_size=file.content_length,
                is_cover=(idx == 0)
                )
            db.session.add(product_image)
            product.images.append(product_image)
            
    except Exception as e:
        raise ValueError(f"Media processing failed: {str(e)}")


def uploader1(file, upload_dir=None):
    """ 
    Uploads any kind of file/media/image/format ['.jpg', '.jpeg', '.png', '.webp', '.svg', '.gif', '.bmp'].
    
    Parameters:
        file: The file to upload.
        upload_dir: Optional. Custom directory to upload the file to. Defaults to 'static/images/uploads'.
    
    Returns:
        str: The full path of the uploaded file if successful, error message otherwise.
    """
    try:
        if file and file.filename:
            file_content = file.read()
            file_hash = hashlib.md5(file_content).hexdigest()

            # Set default upload directory if not provided
            upload_folder = upload_dir or path.join(current_app.root_path, f"{current_app.config['MEDIA_LOCATION']}/products")
            
            if not path.exists(upload_folder):
                makedirs(upload_folder, exist_ok=True)  # Ensure the directory exists

            output_size = (200, 300)
            existing_files = listdir(upload_folder)
            
            # Extract the original filename (without extension)
            _, file_extension = path.splitext(file.filename)
            cleaned_filename = secure_filename(file.filename.rsplit('.', 1)[0]).lower()  # Clean the filename
            file_name = f"{cleaned_filename}{file_extension.lower()}"
            full_path = path.join(upload_folder, file_name)

            # Check for existing files
            if file_name in existing_files:
                return full_path  # Return the full path if the file already exists
            
            for existing_file in existing_files:
                existing_file_path = path.join(upload_folder, existing_file)
                if path.isfile(existing_file_path):
                    with open(existing_file_path, 'rb') as ef:
                        existing_file_content = ef.read()
                        existing_file_hash = hashlib.md5(existing_file_content).hexdigest()
                        if existing_file_hash == file_hash:
                            return existing_file_path  # Return the full path of the existing file

            # Handle different file types
            if file_extension.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
                img = cv2.imdecode(np.frombuffer(file_content, np.uint8), -1)
                if img is None:
                    raise ValueError("Invalid image format")
                img = cv2.resize(img, output_size, interpolation=cv2.INTER_AREA)
                cv2.imwrite(full_path, img)
            elif file_extension.lower() in ['.mp4', '.mov', '.webm', '.avi']:
                with open(full_path, 'wb') as video_file:
                    video_file.write(file_content)
            elif file_extension.lower() == '.svg':
                with open(full_path, 'wb') as svg_file:
                    svg_file.write(file_content)
            else:
                raise ValueError("Unsupported file format")

            return full_path  # Return the full file path of the uploaded file

        return error_response('Please choose a file to upload')
    
    except (ValueError, Exception) as e:
        return error_response(f"Error processing the file: {str(e)}")


def uploader2(file, upload_dir=None):
    """
    Uploads files to the specified directory and returns accessible URLs.
    
    Parameters:
        file: The file to upload (FileStorage object)
        upload_dir: Optional full path for upload directory
    
    Returns:
        str: Full URL of the uploaded file or error message
    """
    try:
        if not file or not file.filename:
            return error_response('No file selected')

        # Get configuration
        MEDIA_LOCATION = current_app.config.get('MEDIA_LOCATION', 'static/images/')
        host_url = request.host_url.rstrip('/')  # Remove trailing slash

        # Determine upload path
        if upload_dir:
            # Use provided directory as absolute path
            upload_path = upload_dir
            web_path_prefix = path.relpath(upload_dir, current_app.root_path).replace('\\', '/')
        else:
            # Use default media location + products
            default_dir = 'products'
            upload_path = path.join(current_app.root_path, MEDIA_LOCATION, default_dir)
            web_path_prefix = f"{MEDIA_LOCATION.rstrip('/')}/{default_dir}"

        # Create directory if needed
        makedirs(upload_path, exist_ok=True)

        # Generate safe filename with hash
        orig_filename = secure_filename(file.filename)
        name, ext = path.splitext(orig_filename)
        file_content = file.read()
        file_hash = hashlib.md5(file_content).hexdigest()
        unique_name = f"{name}_{file_hash[:8]}{ext.lower()}"
        save_path = path.join(upload_path, unique_name)

        # Check for existing file
        if path.exists(save_path):
            return f"{host_url}/{web_path_prefix}/{unique_name}"

        # Process and save file
        file.seek(0)  # Reset file pointer
        if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
            # Process image
            img = cv2.imdecode(np.frombuffer(file_content, np.uint8), -1)
            if img is None:
                raise ValueError("Invalid image file")
            img = cv2.resize(img, (200, 300), interpolation=cv2.INTER_AREA)
            cv2.imwrite(save_path, img)
        else:
            # Save non-image files directly (including videos)
            file.save(save_path)

        # Construct URL
        return f"{host_url}/{web_path_prefix}/{unique_name}"

    except Exception as e:
        current_app.logger.error(f"Upload error: {str(e)}")
        return error_response(f"File upload failed: {str(e)}")


# # MEDIA_LOCATION = "static/images/"
def uploader3(file, upload_dir=None):
    """ 
    Uploads any kind of file/media/image/format ['.jpg', '.jpeg', '.png', '.webp', '.svg', '.gif', '.bmp'].
    
    Parameters:
        file: The file to upload.
        upload_dir: Optional. Custom directory to upload the file to. Defaults to 'static/images/uploads'.
    
    Returns:
        str: The URL of the uploaded file if successful, error message otherwise.
    """
    MEDIA_LOCATION = current_app.config['MEDIA_LOCATION']
    HOST_URL = request.host_url
    try:
        if file and file.filename:
            file_content = file.read()
            file_hash = hashlib.md5(file_content).hexdigest()

            # Set default upload directory if not provided
            # upload_folder = upload_dir or path.join(current_app.root_path, f"{MEDIA_LOCATION}/products")
            upload_folder = upload_dir or path.join(request.host_url, f"{MEDIA_LOCATION}/products")
            
            if not path.exists(upload_folder):
                makedirs(upload_folder, exist_ok=True)  # Ensure the directory exists

            output_size = (200, 300)
            existing_files = listdir(upload_folder)
            
            # Extract the original filename (without extension)
            _, file_extension = path.splitext(file.filename)
            cleaned_filename = secure_filename(file.filename.rsplit('.', 1)[0]).lower()  # Clean the filename
            file_name = f"{cleaned_filename}{file_extension.lower()}"
            full_path = path.join(upload_folder, file_name)

            # Check for existing files
            if file_name in existing_files:
                return f"{HOST_URL}/{MEDIA_LOCATION}products/{file_name}"  # Return the URL if the file already exists
            
            for existing_file in existing_files:
                existing_file_path = path.join(upload_folder, existing_file)
                if path.isfile(existing_file_path):
                    with open(existing_file_path, 'rb') as ef:
                        existing_file_content = ef.read()
                        existing_file_hash = hashlib.md5(existing_file_content).hexdigest()
                        if existing_file_hash == file_hash:
                            return f"{HOST_URL}/{MEDIA_LOCATION}products/{existing_file}"  # Return the URL of the existing file

            # Handle different file types
            if file_extension.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
                img = cv2.imdecode(np.frombuffer(file_content, np.uint8), -1)
                if img is None:
                    raise ValueError("Invalid image format")
                img = cv2.resize(img, output_size, interpolation=cv2.INTER_AREA)
                cv2.imwrite(full_path, img)
            elif file_extension.lower() in ['.mp4', '.mov', '.webm', '.avi']:
                with open(full_path, 'wb') as video_file:
                    video_file.write(file_content)
            elif file_extension.lower() == '.svg':
                with open(full_path, 'wb') as svg_file:
                    svg_file.write(file_content)
            else:
                raise ValueError("Unsupported file format")

            return f"{HOST_URL}/{MEDIA_LOCATION}products/{file_name}"  # Return the URL of the uploaded file

        return error_response('Please choose a file to upload')
    
    except (ValueError, Exception) as e:
        return error_response(f"Error processing the file: {str(e)}")

# def uploader(file, upload_dir=None):
#     """ 
#     Uploads files to the server and returns accessible URLs.
    
#     Parameters:
#         file: The file to upload
#         upload_dir: Optional custom directory (relative to MEDIA_LOCATION)
    
#     Returns:
#         str: URL of uploaded file or error message
#     """
#     try:
#         if not file or not file.filename:
#             return error_response('No file selected')

#         # Get configuration
#         MEDIA_ROOT = path.join(current_app.root_path, current_app.config['MEDIA_LOCATION'])
#         HOST_URL = current_app.config.get('HOST_URL', request.host_url)

#         # Create upload path
#         relative_upload_path = upload_dir or 'products'
#         upload_path = path.join(MEDIA_ROOT, relative_upload_path)
        
#         # Ensure directory exists
#         makedirs(upload_path, exist_ok=True)

#         # Generate safe filename
#         orig_filename = secure_filename(file.filename)
#         name, ext = path.splitext(orig_filename)
#         file_hash = hashlib.md5(file.read()).hexdigest()
#         file.seek(0)  # Reset file pointer after reading

#         # Create unique filename
#         unique_name = f"{name}_{file_hash[:8]}{ext.lower()}"
#         save_path = path.join(upload_path, unique_name)
#         web_path = path.join(relative_upload_path, unique_name)

#         # Check for existing file
#         if path.exists(save_path):
#             return f"{HOST_URL}/{web_path.replace('\\', '/')}"

#         # Process and save file
#         if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
#             img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), -1)
#             if img is None:
#                 raise ValueError("Invalid image file")
#             img = cv2.resize(img, (200, 300), interpolation=cv2.INTER_AREA)
#             cv2.imwrite(save_path, img)
#         else:
#             file.save(save_path)

#         return f"{HOST_URL}/{web_path.replace('\\', '/')}"

#     except Exception as e:
#         current_app.logger.error(f"Upload error: {str(e)}")
#         return error_response(f"File upload failed: {str(e)}")


def uploader4(file, upload_subdir=None):
    """
    Secure file upload handler with proper URL generation
    Returns: (url, error) tuple
    """
    try:
        # Validate input
        if not file or not file.filename:
            return None, "No file selected"

        # Get configuration
        media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
        host_url = request.host_url.rstrip('/')
        
        # Create upload directory structure
        upload_rel_path = Path('products') if not upload_subdir else Path(upload_subdir)
        upload_full_path = media_root / upload_rel_path
        upload_full_path.mkdir(parents=True, exist_ok=True)
        # 
#                 # Configuration
#         media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
#         host_url = request.host_url.rstrip('/')
        
#         # Filesystem paths
#         rel_upload_dir = Path(upload_subdir) if upload_subdir else Path('')
#         fs_upload_dir = media_root / rel_upload_dir
#         fs_upload_dir.mkdir(parents=True, exist_ok=True)

# # 
        # Generate secure filename
        orig_filename = secure_filename(file.filename)
        name, ext = path.splitext(orig_filename)
        file_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)  # Reset file pointer

        # Create unique filename
        unique_name = f"{name[:50]}_{file_hash[:8]}{ext.lower()}"
        save_path = upload_full_path / unique_name

        # Check for existing file
        if save_path.exists():
            return f"{host_url}/{current_app.config['MEDIA_LOCATION']}/{upload_rel_path}/{unique_name}", None

        # Process and save file
        if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
            img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), -1)
            if img is None:
                raise ValueError("Invalid image file")
            cv2.imwrite(str(save_path), cv2.resize(img, (512, 480)))
        else:  # Handle videos and other files
            file.save(str(save_path))

        # Generate clean URL
        url_path = f"/{current_app.config['MEDIA_LOCATION']}/{upload_rel_path}/{unique_name}".replace('//', '/')
        return f"{host_url}{url_path}", None

    except Exception as e:
        current_app.logger.error(f"Upload error: {str(e)}")
        return None, f"File upload failed: {str(e)}"

def uploader5(file, upload_subdir=None, dimensions=None):
    """
    Secure file upload handler with proper URL generation
    Args:
        file: File object to upload
        upload_subdir: Subdirectory within media root
        dimensions: Optional tuple (width, height) for image resizing
    Returns: (url, error) tuple
    """
    try:
        # Validate input
        if not file or not file.filename:
            return None, "No file selected"

        # Get configuration
        media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
        host_url = request.host_url.rstrip('/')
        
        # Create upload directory structure
        # upload_rel_path = Path('products') if not upload_subdir else Path(upload_subdir)
        upload_rel_path = Path(upload_subdir.replace('\\', '/')) if upload_subdir else Path('products')
        upload_full_path = (media_root / upload_rel_path).resolve()
        
        upload_full_path.mkdir(parents=True, exist_ok=True)

        # Generate secure filename
        orig_filename = secure_filename(file.filename)
        name, ext = path.splitext(orig_filename)
        file_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)  # Reset file pointer

        # Create unique filename
        unique_name = f"{name[:50]}_{file_hash[:8]}{ext.lower()}"
        save_path = upload_full_path / unique_name

        # Check for existing file
        if save_path.exists():
            return f"{host_url}/{current_app.config['MEDIA_LOCATION']}/{upload_rel_path}/{unique_name}", None

        # Process and save file
        if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
            img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), -1)
            if img is None:
                raise ValueError("Invalid image file")
            
            # Resize if dimensions are provided, otherwise keep original size
            if dimensions:
                img = cv2.resize(img, dimensions)
            cv2.imwrite(str(save_path), img)
        else:  # Handle videos and other files
            file.save(str(save_path))

        # Generate clean URL
        # url_path = f"/{current_app.config['MEDIA_LOCATION']}/{upload_rel_path}/{unique_name}".replace('//', '/')
        # return f"{host_url}{url_path}", None
        
        # Generate clean URL - FIXED VERSION
        url_path = Path(current_app.config['MEDIA_LOCATION']) / upload_rel_path / unique_name
        clean_url = str(url_path).replace('\\', '/') # Convert to forward slashes and normalize path
        clean_url = f"/{clean_url}".replace('//', '/')  # Remove any accidental double slashes
        return f"{host_url}{clean_url}", None

    except Exception as e:
        current_app.logger.error(f"Upload error: {str(e)}")
        return None, f"File upload failed: {str(e)}"
    

def uploader3(file, upload_dir=None):
    """ 
    Uploads any kind of file/media/image/format ['.jpg', '.jpeg', '.png', '.webp', '.svg', '.gif', '.bmp'].
    
    Parameters:
        file: The file to upload.
        upload_dir: Optional. Custom directory to upload the file to. Defaults to the app's MEDIA_LOCATION.
    
    Returns:
        str: The URL of the uploaded file if successful, error message otherwise.
    """
    try:
        if file and file.filename:
            file_content = file.read()
            file_hash = hashlib.md5(file_content).hexdigest()

            # Use app configuration for media location
            media_location = current_app.config.get('MEDIA_LOCATION', 'static/images/')
            upload_folder = upload_dir or path.join(current_app.root_path, media_location, 'products')
            
            if not path.exists(upload_folder):
                makedirs(upload_folder, exist_ok=True)  # Ensure the directory exists

            output_size = (200, 300)
            existing_files = listdir(upload_folder)
            
            # Extract the original filename (without extension)
            _, file_extension = path.splitext(file.filename)
            cleaned_filename = secure_filename(file.filename.rsplit('.', 1)[0]).lower()  # Clean the filename
            file_name = f"{cleaned_filename}{file_extension.lower()}"
            full_path = path.join(upload_folder, file_name)

            # Check for existing files
            if file_name in existing_files:
                return construct_file_url(media_location, file_name)  # Return the URL if the file already exists
            
            for existing_file in existing_files:
                existing_file_path = path.join(upload_folder, existing_file)
                if path.isfile(existing_file_path):
                    with open(existing_file_path, 'rb') as ef:
                        existing_file_content = ef.read()
                        existing_file_hash = hashlib.md5(existing_file_content).hexdigest()
                        if existing_file_hash == file_hash:
                            return construct_file_url(media_location, existing_file)  # Return the URL of the existing file

            # Handle different file types
            if file_extension.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
                img = cv2.imdecode(np.frombuffer(file_content, np.uint8), -1)
                if img is None:
                    raise ValueError("Invalid image format")
                img = cv2.resize(img, output_size, interpolation=cv2.INTER_AREA)
                cv2.imwrite(full_path, img)
            elif file_extension.lower() in ['.mp4', '.mov', '.webm', '.avi']:
                with open(full_path, 'wb') as video_file:
                    video_file.write(file_content)
            elif file_extension.lower() == '.svg':
                with open(full_path, 'wb') as svg_file:
                    svg_file.write(file_content)
            else:
                raise ValueError("Unsupported file format")

            return construct_file_url(media_location, file_name)  # Return the URL of the uploaded file

        return error_response('Please choose a file to upload')
    
    except (ValueError, Exception) as e:
        return error_response(f"Error processing the file: {str(e)}")

def construct_file_url(media_location, file_name):
    """Constructs the full URL for the uploaded file."""
    host = request.host_url.rstrip('/')  # Get the base URL (including port)
    return f"{host}/{media_location}products/{file_name}"
