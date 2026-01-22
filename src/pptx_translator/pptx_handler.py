"""PPTX Handler - Extract and manipulate text from PPTX files."""

import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import List, Tuple
from lxml import etree


class PPTXHandler:
    """Handle PPTX file extraction, text manipulation, and repacking."""

    # XML namespaces used in PPTX files
    NAMESPACES = {
        'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
        'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    }

    def __init__(self, pptx_path: str):
        """Initialize with path to PPTX file."""
        self.pptx_path = Path(pptx_path)
        if not self.pptx_path.exists():
            raise FileNotFoundError(f"PPTX file not found: {pptx_path}")
        
        self.temp_dir = None
        self.slide_files = []

    def __enter__(self):
        """Context manager entry - extract PPTX."""
        self.extract()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup temp directory."""
        self.cleanup()

    def extract(self) -> Path:
        """Extract PPTX to temporary directory."""
        self.temp_dir = Path(tempfile.mkdtemp(prefix="pptx_translator_"))
        
        with zipfile.ZipFile(self.pptx_path, 'r') as zip_ref:
            zip_ref.extractall(self.temp_dir)
        
        # Find all slide XML files
        slides_dir = self.temp_dir / "ppt" / "slides"
        if slides_dir.exists():
            self.slide_files = sorted(
                slides_dir.glob("slide*.xml"),
                key=lambda x: int(''.join(filter(str.isdigit, x.stem)))
            )
        
        return self.temp_dir

    def get_all_texts(self) -> List[Tuple[Path, str, str, etree._Element]]:
        """
        Extract all text elements from all slides.
        
        Returns:
            List of tuples: (file_path, xpath, text_content, element)
        """
        texts = []
        
        for slide_file in self.slide_files:
            tree = etree.parse(str(slide_file))
            root = tree.getroot()
            
            # Find all text elements (<a:t>)
            text_elements = root.xpath('.//a:t', namespaces=self.NAMESPACES)
            
            for elem in text_elements:
                if elem.text and elem.text.strip():
                    # Build XPath to this specific element
                    xpath = tree.getpath(elem)
                    texts.append((slide_file, xpath, elem.text, elem))
        
        return texts
    
    def get_texts_by_slide(self) -> dict:
        """
        Extract all text elements grouped by slide, combining texts within paragraphs.
        
        PowerPoint often splits text within a paragraph into multiple <a:t> elements.
        This method combines them back into complete sentences/phrases per paragraph.
        
        Returns:
            Dict mapping slide_file to list of (xpath, combined_text, paragraph_element) tuples
        """
        texts_by_slide = {}
        
        for slide_file in self.slide_files:
            tree = etree.parse(str(slide_file))
            root = tree.getroot()
            
            # Find all paragraphs (<a:p>) instead of individual text elements
            paragraphs = root.xpath('.//a:p', namespaces=self.NAMESPACES)
            
            slide_texts = []
            for para in paragraphs:
                # Get all text elements within this paragraph
                text_elements = para.xpath('.//a:t', namespaces=self.NAMESPACES)
                
                if text_elements:
                    # Combine all texts within the paragraph
                    combined_text = ''.join(elem.text or '' for elem in text_elements)
                    
                    if combined_text.strip():
                        # Use paragraph xpath for reference
                        xpath = tree.getpath(para)
                        
                        # Store: (xpath, combined_text, paragraph_element, text_elements)
                        slide_texts.append((xpath, combined_text, para, text_elements))
            
            if slide_texts:
                texts_by_slide[slide_file] = slide_texts
        
        return texts_by_slide

    def update_text(self, slide_file: Path, xpath: str, new_text: str):
        """
        Update a paragraph's text by replacing all <a:t> elements within it.
        
        Since we now work with paragraphs (combined text), we need to:
        1. Find the paragraph by xpath
        2. Put the translated text in the first <a:t> element
        3. Clear all other <a:t> elements
        
        Args:
            slide_file: Path to the slide XML file
            xpath: XPath to the paragraph element
            new_text: New combined text content
        """
        tree = etree.parse(str(slide_file))
        root = tree.getroot()
        
        # Find the paragraph element by xpath
        paragraphs = root.xpath(xpath, namespaces=self.NAMESPACES)
        
        if paragraphs:
            para = paragraphs[0]
            
            # Find all text elements within this paragraph
            text_elements = para.xpath('.//a:t', namespaces=self.NAMESPACES)
            
            if text_elements:
                # Put all translated text in the first <a:t> element
                text_elements[0].text = new_text
                
                # Clear all other <a:t> elements in this paragraph
                for elem in text_elements[1:]:
                    elem.text = ''
            
            # Write back to file with proper XML declaration
            tree.write(
                str(slide_file),
                xml_declaration=True,
                encoding='utf-8',
                standalone=True
            )

    def repack(self, output_path: str) -> Path:
        """
        Repack the modified PPTX from temporary directory.
        
        Args:
            output_path: Path for the output PPTX file
            
        Returns:
            Path to the created PPTX file
        """
        output_path = Path(output_path)
        
        # Remove existing file if it exists
        if output_path.exists():
            output_path.unlink()
        
        # Create ZIP file (PPTX is just a ZIP)
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(self.temp_dir):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(self.temp_dir)
                    zipf.write(file_path, arcname)
        
        return output_path

    def cleanup(self):
        """Remove temporary directory."""
        if self.temp_dir and self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)

    def remove_modify_verifier(self):
        """
        Remove the modifyVerifier protection from presentation.xml.
        This removes the password protection that prevents editing.
        """
        presentation_file = self.temp_dir / "ppt" / "presentation.xml"
        
        if not presentation_file.exists():
            return
        
        tree = etree.parse(str(presentation_file))
        root = tree.getroot()
        
        # Find and remove modifyVerifier elements
        verifiers = root.xpath('.//p:modifyVerifier', namespaces=self.NAMESPACES)
        
        for verifier in verifiers:
            verifier.getparent().remove(verifier)
        
        if verifiers:
            tree.write(
                str(presentation_file),
                xml_declaration=True,
                encoding='utf-8',
                standalone=True
            )
