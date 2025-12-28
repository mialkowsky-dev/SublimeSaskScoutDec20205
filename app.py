import streamlit as st
import folium
from streamlit_folium import st_folium
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import base64
import io

def get_decimal_from_dms(dms, ref):
    degrees = dms[0]
    minutes = dms[1]
    seconds = dms[2]
    decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
    if ref in ['S', 'W']:
        decimal = -decimal
    return decimal

def get_coordinates(image):
    exif_data = image._getexif()
    if not exif_data:
        return None
    gps_info = {}
    for tag, value in exif_data.items():
        tag_name = TAGS.get(tag, tag)
        if tag_name == "GPSInfo":
            for t in value:
                sub_tag = GPSTAGS.get(t, t)
                gps_info[sub_tag] = value[t]
    if "GPSLatitude" in gps_info and "GPSLongitude" in gps_info:
        lat = get_decimal_from_dms(gps_info["GPSLatitude"], gps_info["GPSLatitudeRef"])
        lon = get_decimal_from_dms(gps_info["GPSLongitude"], gps_info["GPSLongitudeRef"])
        return lat, lon
    return None

def image_to_base64(image, max_size=(200, 200)):
    img_copy = image.copy()
    img_copy.thumbnail(max_size)
    buffered = io.BytesIO()
    img_copy.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode()

st.set_page_config(page_title="Photo Mapper", layout="wide")
st.title("📸 Photo Map Plotter")
st.markdown("Upload images containing GPS data to see them on the map.")

uploaded_files = st.file_uploader("Choose photos...", type=['jpg', 'jpeg', 'png'], accept_multiple_files=True)

if uploaded_files:
    map_data = []
    progress_bar = st.progress(0)
    for i, file in enumerate(uploaded_files):
        try:
            image = Image.open(file)
            coords = get_coordinates(image)
            if coords:
                b64_str = image_to_base64(image)
                map_data.append({"lat": coords[0], "lon": coords[1], "name": file.name, "img_b64": b64_str})
        except Exception:
            pass
        progress_bar.progress((i + 1) / len(uploaded_files))

    if map_data:
        avg_lat = sum(d['lat'] for d in map_data) / len(map_data)
        avg_lon = sum(d['lon'] for d in map_data) / len(map_data)
        m = folium.Map(location=[avg_lat, avg_lon], zoom_start=12)
        for item in map_data:
            html = f"""<div style="text-align:center;"><p>{item['name']}</p><img src="data:image/jpeg;base64,{item['img_b64']}" width="200"></div>"""
            iframe = folium.IFrame(html, width=220, height=220)
            popup = folium.Popup(iframe, max_width=250)
            folium.Marker([item['lat'], item['lon']], popup=popup, tooltip=item['name']).add_to(m)
        st_folium(m, width=1000, height=600)
    else:
        st.info("No images with valid GPS data were uploaded.")