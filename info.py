import os.path 
from PIL import Image
from datetime import datetime


def get_docx(path):
    print(f"Вызывается get_docx для файла {path}")

get_docx.attr = []

def get_xslx(path):
    return {}

get_xslx.attr = []

def get_png(path):
    return {
         'width': 0,
         'height': 0,
    }

get_png.attr = ["width", "height"]

def get_jpg(path):
    im = Image.open(path)
    width, height = im.size

    return {
        "width": width,
        "height":  height,
    }

get_jpg.attr = ["width", "height"]


def get_inf(path):
    return {}

get_inf.attr = []

def get_unknown(path):
    return {}

get_unknown.attr = []

def get_default(path):
    return {
         'size': os.path.getsize(path),
         'path': path,
         'ext': path.split(".")[-1].lower(),
         'mtime': datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y-%m-%d %H:%M:%S'),
         'ctime': datetime.fromtimestamp(os.path.getctime(path)).strftime('%Y-%m-%d %H:%M:%S'),
    }

get_default.attr = ["size", "path", "ext", "ext", "mtime", "ctime"]
