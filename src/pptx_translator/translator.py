"""Context-aware translator for PPTX files using DeepL API."""

import os
import time
from typing import Optional, List
import deepl


class DeepLTranslator:
    """
    Context-aware translator using DeepL API.
    
    Supports paragraph-level translation with context awareness for
    professional translations (legal, formal, technical contexts).
    """

    def __init__(self, api_key: str):
        """
        Initialize DeepL translator.
        
        Args:
            api_key: DeepL API key (free or pro)
        """
        if not api_key or api_key == "your_api_key_here":
            raise ValueError(
                "Please set DEEPL_API_KEY environment variable or in .env file.\n"
                "Get your free API key at: https://www.deepl.com/pro-api"
            )
        
        self.translator = deepl.Translator(api_key)
        
    def get_usage(self) -> dict:
        """Get current API usage statistics."""
        usage = self.translator.get_usage()
        return {
            "character_count": usage.character.count,
            "character_limit": usage.character.limit,
            "percentage_used": (usage.character.count / usage.character.limit * 100) if usage.character.limit else 0
        }

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        preserve_formatting: bool = True,
        retry_count: int = 3
    ) -> str:
        """
        Translate text with automatic retry on rate limits.
        
        Args:
            text: Text to translate
            source_lang: Source language code (e.g., 'EN', 'DE')
            target_lang: Target language code (e.g., 'DE', 'EN')
            preserve_formatting: Preserve line breaks and formatting
            retry_count: Number of retries on rate limit (default: 3)
            
        Returns:
            Translated text
        """
        if not text.strip():
            return text
        
        # Translate with retry logic
        for attempt in range(retry_count):
            try:
                result = self.translator.translate_text(
                    text,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    preserve_formatting=preserve_formatting,
                )
                return result.text
                
            except deepl.DeepLException as e:
                if "Too many requests" in str(e) and attempt < retry_count - 1:
                    # Wait with exponential backoff
                    wait_time = (attempt + 1) * 2
                    time.sleep(wait_time)
                    continue
                else:
                    raise

    def translate_batch(
        self,
        texts: List[str],
        source_lang: str,
        target_lang: str,
        preserve_formatting: bool = True,
        retry_count: int = 3
    ) -> List[str]:
        """
        Translate multiple texts in a single API request.
        
        Note: This method is deprecated. Use translate_slide_context() or
        translate_entire_document() for better quality context-aware translation.
        
        Args:
            texts: List of texts to translate
            source_lang: Source language code (e.g., 'EN', 'DE')
            target_lang: Target language code (e.g., 'DE', 'EN')
            preserve_formatting: Preserve line breaks and formatting
            retry_count: Number of retries on rate limit (default: 3)
            
        Returns:
            List of translated texts in the same order
        """
        if not texts:
            return []
        
        # Filter out empty texts but remember their positions
        non_empty_indices = []
        non_empty_texts = []
        
        for i, text in enumerate(texts):
            if text.strip():
                non_empty_indices.append(i)
                non_empty_texts.append(text)
        
        if not non_empty_texts:
            return texts
        
        # Translate batch with retry logic
        for attempt in range(retry_count):
            try:
                # The official DeepL client accepts a list!
                results = self.translator.translate_text(
                    non_empty_texts,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    preserve_formatting=preserve_formatting,
                )
                
                # Results is a list of TextResult objects
                translated_texts = [r.text for r in results]
                break
                
            except deepl.DeepLException as e:
                if "Too many requests" in str(e) and attempt < retry_count - 1:
                    wait_time = (attempt + 1) * 2
                    time.sleep(wait_time)
                    continue
                else:
                    raise
        
        # Reconstruct full list with empty texts in original positions
        result = list(texts)  # Copy original list
        for i, translated in zip(non_empty_indices, translated_texts):
            result[i] = translated
        
        return result
    
    def translate_slide_context(
        self,
        texts: List[str],
        source_lang: str,
        target_lang: str,
        context: str = "formal",
        preserve_formatting: bool = True,
        retry_count: int = 3
    ) -> List[str]:
        """
        Translate multiple texts as a single context block for better quality.
        
        Instead of translating ["Why", "this", "matters"] separately, we combine
        them with newlines and translate as one block. DeepL preserves line breaks,
        so we can split back reliably while maintaining context.
        
        Args:
            texts: List of texts to translate
            source_lang: Source language code
            target_lang: Target language code
            context: Context hint ("formal", "legal", "technical")
            preserve_formatting: Preserve line breaks (must be True for this method)
            retry_count: Number of retries on rate limit
            
        Returns:
            List of translated texts in the same order (1:1 mapping guaranteed)
        """
        if not texts:
            return []
        
        # Filter empty texts but remember their positions
        non_empty_indices = []
        non_empty_texts = []
        
        for i, text in enumerate(texts):
            if text.strip():
                non_empty_indices.append(i)
                non_empty_texts.append(text)
        
        if not non_empty_texts:
            return texts
        
        # Combine all texts with newline separator
        # DeepL preserves newlines when preserve_formatting=True
        combined_text = "\n".join(non_empty_texts)
        
        # Determine formality based on context
        formality = "prefer_more" if context in ["formal", "legal"] else "default"
        
        # Translate the combined text with retry logic
        for attempt in range(retry_count):
            try:
                result = self.translator.translate_text(
                    combined_text,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    preserve_formatting=True,  # Critical: must preserve newlines
                    formality=formality,  # Use formal style for legal/formal content
                )
                translated_combined = result.text
                break
                
            except deepl.DeepLException as e:
                if "Too many requests" in str(e) and attempt < retry_count - 1:
                    wait_time = (attempt + 1) * 2
                    time.sleep(wait_time)
                    continue
                else:
                    raise
        
        # Split translated text back by newlines
        translated_parts = translated_combined.split("\n")
        
        # Handle mismatch in line count (shouldn't happen, but be safe)
        if len(translated_parts) != len(non_empty_texts):
            # Fallback: pad or truncate to match
            if len(translated_parts) < len(non_empty_texts):
                # Pad with original texts
                translated_parts.extend(non_empty_texts[len(translated_parts):])
            else:
                # Truncate
                translated_parts = translated_parts[:len(non_empty_texts)]
        
        # Reconstruct full list with empty texts in original positions
        result = list(texts)  # Copy original list
        for i, translated in zip(non_empty_indices, translated_parts):
            result[i] = translated
        
        return result

    def translate_entire_document(
        self,
        slides_data: List[List[str]],
        source_lang: str,
        target_lang: str,
        context: str = "formal",
        retry_count: int = 3
    ) -> List[List[str]]:
        """
        Translate entire document in ONE request for best quality and consistency.
        
        Combines all slides with "---" separator (Markdown convention) and all texts
        within slides with newlines. This gives maximum context and ensures consistent
        terminology across the entire presentation.
        
        Args:
            slides_data: List of text lists, one per slide
            source_lang: Source language code
            target_lang: Target language code
            context: Context hint for formality ("formal", "legal", "technical")
            retry_count: Number of retries on rate limit
            
        Returns:
            List of translated text lists, maintaining same structure
        """
        if not slides_data:
            return []
        
        # Combine entire document with slide separators
        slide_separator = "\n\n---\n\n"  # Double newline for better separation
        slide_blocks = []
        slide_text_counts = []  # Track how many texts per slide for splitting
        
        for slide_texts in slides_data:
            # Filter non-empty texts
            non_empty = [t for t in slide_texts if t.strip()]
            if non_empty:
                slide_blocks.append("\n".join(non_empty))
                slide_text_counts.append(len(non_empty))
            else:
                slide_blocks.append("")
                slide_text_counts.append(0)
        
        # Combine all slides into one document
        combined_document = slide_separator.join(slide_blocks)
        
        # Check size (DeepL limit: ~128KB)
        doc_size = len(combined_document.encode('utf-8'))
        if doc_size > 120000:  # 120KB safety margin
            raise ValueError(
                f"Document too large ({doc_size} bytes). "
                "Please use per-slide translation instead."
            )
        
        # Determine formality based on context
        formality = "prefer_more" if context in ["formal", "legal"] else "default"
        
        # Translate entire document with retry logic
        for attempt in range(retry_count):
            try:
                # Use formality parameter for better quality in formal contexts
                result = self.translator.translate_text(
                    combined_document,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    preserve_formatting=True,
                    formality=formality,
                )
                translated_document = result.text
                break
                
            except deepl.DeepLException as e:
                if "Too many requests" in str(e) and attempt < retry_count - 1:
                    wait_time = (attempt + 1) * 2
                    time.sleep(wait_time)
                    continue
                else:
                    raise
        
        # Split back into slides (handle both \n\n---\n\n and \n---\n)
        # Some translations might compress the separators
        translated_slides = []
        for sep in [slide_separator, "\n---\n"]:
            if sep in translated_document:
                translated_slides = translated_document.split(sep)
                break
        
        if not translated_slides:
            # Fallback: no separator found, treat as single slide
            translated_slides = [translated_document]
        
        # Split each slide back into individual texts
        result = []
        for i, (slide_block, expected_count) in enumerate(zip(translated_slides, slide_text_counts)):
            if expected_count == 0:
                result.append(slides_data[i])  # Keep original empty slide
                continue
            
            translated_texts = slide_block.split("\n")
            
            # Handle count mismatch
            if len(translated_texts) != expected_count:
                # Pad or truncate
                if len(translated_texts) < expected_count:
                    # Pad with original texts
                    original_non_empty = [t for t in slides_data[i] if t.strip()]
                    translated_texts.extend(original_non_empty[len(translated_texts):])
                else:
                    # Truncate
                    translated_texts = translated_texts[:expected_count]
            
            # Reconstruct with empty texts in original positions
            final_texts = []
            translated_idx = 0
            for orig_text in slides_data[i]:
                if orig_text.strip():
                    final_texts.append(translated_texts[translated_idx])
                    translated_idx += 1
                else:
                    final_texts.append(orig_text)
            
            result.append(final_texts)
        
        return result

    def translate_with_glossary(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        glossary_terms: Optional[dict] = None
    ) -> str:
        """
        Translate with custom glossary for consistent terminology.
        
        Args:
            text: Text to translate
            source_lang: Source language code
            target_lang: Target language code
            glossary_terms: Dict of source -> target term mappings
            
        Returns:
            Translated text
        """
        # Simple replacement for now - DeepL glossary API is more complex
        # and requires glossary creation/management
        translated = self.translate(text, source_lang, target_lang)
        
        if glossary_terms:
            # Post-process with glossary terms
            for source_term, target_term in glossary_terms.items():
                translated = translated.replace(source_term, target_term)
        
        return translated

    def get_supported_languages(self) -> dict:
        """Get list of supported source and target languages."""
        source_langs = self.translator.get_source_languages()
        target_langs = self.translator.get_target_languages()
        
        return {
            "source": [{"code": lang.code, "name": lang.name} for lang in source_langs],
            "target": [{"code": lang.code, "name": lang.name} for lang in target_langs]
        }
