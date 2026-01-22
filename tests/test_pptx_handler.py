"""Tests for PPTXHandler."""

import pytest
from pathlib import Path
from pptx_translator.pptx_handler import PPTXHandler


class TestPPTXHandler:
    """Test PPTX handler functionality."""
    
    def test_init_with_nonexistent_file(self):
        """Test initialization with non-existent file raises error."""
        with pytest.raises(FileNotFoundError):
            PPTXHandler("nonexistent.pptx")
    
    def test_init_with_valid_file(self, tmp_path):
        """Test initialization with valid PPTX file."""
        # Create a dummy PPTX file (just a zip)
        import zipfile
        pptx_path = tmp_path / "test.pptx"
        with zipfile.ZipFile(pptx_path, 'w') as zf:
            zf.writestr("_rels/.rels", "dummy")
        
        handler = PPTXHandler(str(pptx_path))
        assert handler.pptx_path == pptx_path
        assert handler.temp_dir is None
        assert handler.slide_files == []
    
    def test_context_manager_cleanup(self, tmp_path):
        """Test that context manager cleans up temp directory."""
        import zipfile
        pptx_path = tmp_path / "test.pptx"
        with zipfile.ZipFile(pptx_path, 'w') as zf:
            zf.writestr("_rels/.rels", "dummy")
        
        with PPTXHandler(str(pptx_path)) as handler:
            temp_dir = handler.temp_dir
            assert temp_dir is not None
            assert temp_dir.exists()
        
        # After exiting context, temp dir should be cleaned up
        assert not temp_dir.exists()
    
    def test_get_texts_by_slide_combines_paragraphs(self, tmp_path):
        """Test that get_texts_by_slide combines text elements within paragraphs."""
        import zipfile
        from lxml import etree
        
        # Create a minimal PPTX with a slide containing paragraph with multiple text elements
        pptx_path = tmp_path / "test.pptx"
        with zipfile.ZipFile(pptx_path, 'w') as zf:
            zf.writestr("_rels/.rels", "dummy")
            zf.writestr("[Content_Types].xml", "dummy")
            
            # Create slide with paragraph containing multiple <a:t> elements
            slide_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" 
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
    <p:cSld>
        <p:spTree>
            <p:sp>
                <p:txBody>
                    <a:p>
                        <a:r><a:t>Hello</a:t></a:r>
                        <a:r><a:t> </a:t></a:r>
                        <a:r><a:t>World</a:t></a:r>
                    </a:p>
                </p:txBody>
            </p:sp>
        </p:spTree>
    </p:cSld>
</p:sld>'''
            zf.writestr("ppt/slides/slide1.xml", slide_xml)
        
        with PPTXHandler(str(pptx_path)) as handler:
            texts_by_slide = handler.get_texts_by_slide()
            
            # Should have one slide
            assert len(texts_by_slide) == 1
            
            # Get the texts for the slide
            slide_texts = list(texts_by_slide.values())[0]
            
            # Should have one combined text (paragraph level)
            assert len(slide_texts) == 1
            
            # Text should be combined: "Hello World"
            xpath, text, para, text_elements = slide_texts[0]
            assert text == "Hello World"
            assert len(text_elements) == 3  # Original 3 <a:t> elements
