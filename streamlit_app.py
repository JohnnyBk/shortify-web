# Create the main streamlit app file at root level
cat > streamlit_app.py << 'EOF'
import streamlit as st
import os
import tempfile
import sys
import time
import json

# Add the app directory to path so we can import your modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

# Import your modules
try:
    from main_web import process as process_video_core
    HAS_BACKEND = True
except ImportError as e:
    st.error(f"Backend modules not available: {e}")
    HAS_BACKEND = False

# Page configuration
st.set_page_config(
    page_title="Shortify - Video to Shorts Converter",
    page_icon="🎬",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #FF4B4B;
        text-align: center;
        margin-bottom: 2rem;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        margin: 1rem 0;
    }
    .short-preview {
        border: 2px solid #e0e0e0;
        border-radius: 10px;
        padding: 10px;
        margin: 10px 0;
        text-align: center;
    }
    .progress-info {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #cce7ff;
        border: 1px solid #b3d9ff;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def main():
    st.markdown('<h1 class="main-header">🎬 Shortify</h1>', unsafe_allow_html=True)
    st.markdown("### Convert Long Videos to Multiple Shorts")
    
    # Sidebar for settings
    with st.sidebar:
        st.header("⚙️ Settings")
        top_n = st.slider("Number of Shorts", 1, 10, 3)
        short_duration = st.slider("Short Duration (seconds)", 15, 90, 60)
        enable_face_tracking = st.checkbox("Enable Face Tracking", value=True)
        
        st.markdown("---")
        st.markdown("### 📋 How to Use:")
        st.markdown("1. Paste YouTube URL")
        st.markdown("2. Click 'Generate Shorts'")
        st.markdown("3. Download your shorts!")

    # Main content
    st.subheader("🎥 Enter Video URL")
    video_url = st.text_input("Paste YouTube URL:", placeholder="https://www.youtube.com/watch?v=...")
    
    if st.button("🚀 Generate Shorts", type="primary"):
        if not video_url:
            st.error("❌ Please enter a video URL")
        elif not HAS_BACKEND:
            st.error("❌ Backend modules not available. Please check your deployment.")
        else:
            process_video(video_url, top_n, short_duration, enable_face_tracking)

def process_video(video_url, top_n, short_duration, enable_face_tracking):
    """Process the video using your actual backend"""
    
    # Create temporary directory for output
    with tempfile.TemporaryDirectory() as temp_dir:
        output_dir = os.path.join(temp_dir, "shorts")
        os.makedirs(output_dir, exist_ok=True)
        
        try:
            # Show progress
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Update progress
            def update_progress(step, total_steps, message):
                progress = step / total_steps
                progress_bar.progress(progress)
                status_text.text(f"🔄 {message}")
            
            # Process the video using your actual function
            update_progress(1, 6, "Downloading video...")
            
            # Call your actual processing function
            results = process_video_core(
                url=video_url,
                out_dir=output_dir,
                top_n=top_n,
                duration=short_duration,
                enable_face_tracking=enable_face_tracking
            )
            
            update_progress(6, 6, "Finalizing...")
            time.sleep(1)
            
            # Show completion
            progress_bar.progress(100)
            status_text.text("✅ Processing complete!")
            
            # Display results
            display_results(results, top_n)
            
        except Exception as e:
            st.error(f"❌ Error processing video: {str(e)}")
            st.info("💡 Try a different video or check the URL")

def display_results(results, top_n):
    """Display the generated shorts"""
    st.markdown("---")
    st.subheader("🎉 Your Shorts Are Ready!")
    
    if not results:
        st.warning("No shorts were generated. Please try a different video.")
        return
    
    # Create columns for shorts preview
    cols = st.columns(min(3, len(results)))
    
    for i, result in enumerate(results[:top_n]):
        with cols[i % 3]:
            st.markdown(f'<div class="short-preview">', unsafe_allow_html=True)
            st.markdown(f"### Short #{i+1}")
            
            # Display the actual generated video
            video_path = result.get('path', '')
            if os.path.exists(video_path):
                st.video(video_path)
                
                # Download button for actual file
                with open(video_path, 'rb') as f:
                    video_data = f.read()
                
                st.download_button(
                    label=f"📥 Download Short {i+1}",
                    data=video_data,
                    file_name=f"short_{i+1}.mp4",
                    mime="video/mp4",
                    use_container_width=True
                )
            else:
                st.info("Video preview not available")
                st.download_button(
                    label=f"📥 Download Short {i+1}",
                    data=b"placeholder",
                    file_name=f"short_{i+1}.mp4",
                    mime="video/mp4",
                    disabled=True,
                    use_container_width=True
                )
            
            st.markdown('</div>', unsafe_allow_html=True)
    
    # Show processing stats
    st.markdown("---")
    st.subheader("📊 Processing Summary")
    st.success(f"✅ Successfully generated {len(results)} shorts!")

if __name__ == "__main__":
    main()
EOF