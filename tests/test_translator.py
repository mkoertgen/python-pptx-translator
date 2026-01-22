"""Tests for DeepLTranslator."""

import pytest
from unittest.mock import Mock, patch
from pptx_translator.translator import DeepLTranslator


class TestDeepLTranslator:
    """Test DeepL translator functionality."""
    
    def test_init_with_valid_key(self):
        """Test initialization with valid API key."""
        with patch('pptx_translator.translator.deepl.Translator'):
            translator = DeepLTranslator("test_key_123")
            assert translator is not None
    
    def test_init_without_key_raises_error(self):
        """Test initialization without API key raises ValueError."""
        with pytest.raises(ValueError, match="DEEPL_API_KEY"):
            DeepLTranslator("")
    
    def test_init_with_placeholder_key_raises_error(self):
        """Test initialization with placeholder key raises ValueError."""
        with pytest.raises(ValueError, match="DEEPL_API_KEY"):
            DeepLTranslator("your_api_key_here")
    
    @patch('pptx_translator.translator.deepl.Translator')
    def test_get_usage(self, mock_deepl):
        """Test API usage statistics retrieval."""
        # Setup mock
        mock_usage = Mock()
        mock_usage.character.count = 1000
        mock_usage.character.limit = 500000
        mock_deepl.return_value.get_usage.return_value = mock_usage
        
        translator = DeepLTranslator("test_key")
        usage = translator.get_usage()
        
        assert usage['character_count'] == 1000
        assert usage['character_limit'] == 500000
        assert usage['percentage_used'] == pytest.approx(0.2)
    
    @patch('pptx_translator.translator.deepl.Translator')
    def test_translate_empty_text(self, mock_deepl):
        """Test translating empty text returns empty."""
        translator = DeepLTranslator("test_key")
        result = translator.translate("", "EN", "DE")
        assert result == ""
        mock_deepl.return_value.translate_text.assert_not_called()
    
    @patch('pptx_translator.translator.deepl.Translator')
    def test_translate_whitespace_only(self, mock_deepl):
        """Test translating whitespace-only text returns original."""
        translator = DeepLTranslator("test_key")
        result = translator.translate("   ", "EN", "DE")
        assert result == "   "
        mock_deepl.return_value.translate_text.assert_not_called()
    
    @patch('pptx_translator.translator.deepl.Translator')
    def test_translate_basic(self, mock_deepl):
        """Test basic translation."""
        mock_result = Mock()
        mock_result.text = "Hallo Welt"
        mock_deepl.return_value.translate_text.return_value = mock_result
        
        translator = DeepLTranslator("test_key")
        result = translator.translate("Hello World", "EN", "DE")
        
        assert result == "Hallo Welt"
        mock_deepl.return_value.translate_text.assert_called_once()
    
    @patch('pptx_translator.translator.deepl.Translator')
    def test_translate_slide_context_with_formality(self, mock_deepl):
        """Test slide context translation uses formality for legal context."""
        mock_result = Mock()
        mock_result.text = "Text1\nText2\nText3"
        mock_deepl.return_value.translate_text.return_value = mock_result
        
        translator = DeepLTranslator("test_key")
        texts = ["Text1", "Text2", "Text3"]
        result = translator.translate_slide_context(
            texts, "EN", "DE", context="legal"
        )
        
        assert len(result) == 3
        # Check that formality parameter was used
        call_kwargs = mock_deepl.return_value.translate_text.call_args[1]
        assert call_kwargs['formality'] == 'prefer_more'
    
    @patch('pptx_translator.translator.deepl.Translator')
    def test_translate_slide_context_combines_texts(self, mock_deepl):
        """Test that slide context combines texts with newlines."""
        mock_result = Mock()
        mock_result.text = "Übersetzt1\nÜbersetzt2"
        mock_deepl.return_value.translate_text.return_value = mock_result
        
        translator = DeepLTranslator("test_key")
        texts = ["Text1", "Text2"]
        result = translator.translate_slide_context(texts, "EN", "DE")
        
        # Check that texts were combined
        call_args = mock_deepl.return_value.translate_text.call_args[0]
        assert call_args[0] == "Text1\nText2"
        
        # Check result is split correctly
        assert result == ["Übersetzt1", "Übersetzt2"]
    
    @patch('pptx_translator.translator.deepl.Translator')
    def test_translate_entire_document_uses_separators(self, mock_deepl):
        """Test that entire document translation uses slide separators."""
        mock_result = Mock()
        mock_result.text = "Slide1Text\n\n---\n\nSlide2Text"
        mock_deepl.return_value.translate_text.return_value = mock_result
        
        translator = DeepLTranslator("test_key")
        slides_data = [["Text1"], ["Text2"]]
        result = translator.translate_entire_document(
            slides_data, "EN", "DE"
        )
        
        assert len(result) == 2
        assert len(result[0]) == 1
        assert len(result[1]) == 1
