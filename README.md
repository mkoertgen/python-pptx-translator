# PPTX Translator

Translate PowerPoint (PPTX) files while preserving layout by intelligently managing text length.

## 🎯 Problem

When translating presentations from English to German (or other languages), text typically expands by 30%+, causing:

- Text overflow from text boxes
- Automatic font size reduction
- Broken layouts
- Unreadable slides

## ✨ Solution

This tool uses DeepL API with **paragraph-level context awareness** to:

- Translate complete sentences instead of word-by-word for better quality
- Support formal/legal contexts for professional translations
- Preserve all formatting, layouts, and media
- Warn about significant length changes that may affect layout

## 🚀 Installation

### Using uv (recommended)

```bash
# Install uv if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone or download this project
cd pptx-translator

# Install dependencies and create virtual environment
uv sync

# Activate virtual environment
source .venv/bin/activate  # Linux/Mac
# or
.venv\Scripts\activate  # Windows
```

### Using pip

```bash
pip install -e .
```

## 🔑 Setup DeepL API Key

1. Get a **free** DeepL API key: https://www.deepl.com/pro-api
   - Free tier: 500,000 characters/month
   - No credit card required

2. Create `.env` file:

   ```bash
   cp .env.example .env
   # Edit .env and add your API key
   ```

3. Or set environment variable:
   ```bash
   export DEEPL_API_KEY="your_api_key_here"
   ```

## 📖 Usage

### Basic Translation

```bash
# Translate English to German
pptx-translate translate presentation.pptx -t DE

# Specify source and target languages
pptx-translate translate slides.pptx -s EN -t FR

# Custom output path
pptx-translate translate input.pptx -t DE -o output_de.pptx
```

### Advanced Options

```bash
# Use context for better translation quality (legal/formal/technical/general)
pptx-translate translate slides.pptx -t DE --context legal

# Use bulk mode (translate entire document in one API call for best consistency)
pptx-translate translate slides.pptx -t DE --bulk-mode

# Use per-slide mode (translate slide-by-slide, better for large documents)
pptx-translate translate slides.pptx -t DE --per-slide

# Dry run to see what would be translated
pptx-translate translate slides.pptx -t DE --dry-run
```

### Utility Commands

```bash
# Show supported languages
pptx-translate languages

# Check API usage
pptx-translate usage

# Show help
pptx-translate --help
pptx-translate translate --help
```

## 🌍 Supported Languages

Common language codes:

- `EN` - English
- `DE` - German
- `FR` - French
- `ES` - Spanish
- `IT` - Italian
- `PT` - Portuguese
- `NL` - Dutch
- `PL` - Polish
- `RU` - Russian
- `JA` - Japanese
- `ZH` - Chinese

Use `pptx-translate languages` for the complete list.

## ⚙️ How It Works

1. **Extract**: Unzips PPTX to access XML slide files
2. **Parse**: Uses lxml to find all paragraphs (`<a:p>` tags) and combines text elements within them
3. **Translate**:
   - Bulk mode: Translates entire document in one API call for maximum consistency
   - Per-slide mode: Translates each slide with full context for better quality
   - Context-aware: Uses formality parameter for legal/formal translations
4. **Update**: Writes translated text back to first `<a:t>` element per paragraph
5. **Repack**: Zips everything back into PPTX

## 🎨 Features

- ✅ **Paragraph-level translation** - Translates complete sentences for better quality
- ✅ **Context-aware** - Supports legal, formal, technical, and general contexts
- ✅ **Bulk & Per-slide modes** - Choose between consistency or granular control
- ✅ **Parametric languages** - Any source/target language combination
- ✅ **Progress bar** - Visual feedback during translation
- ✅ **Length warnings** - Alerts for texts that expanded >30%
- ✅ **Dry run mode** - Preview before translating
- ✅ **API usage tracking** - Monitor your quota
- ✅ **Format preservation** - Keeps all layouts, styles, media intact
- ✅ **XML-based** - Direct manipulation, no information loss

## 📊 Example

```bash
$ pptx-translate translate presentation.pptx -t DE --context legal

📄 Input:  presentation.pptx
📄 Output: presentation_translated.pptx
🌐 Translation: EN → DE
📝 Context: Legal

📊 API Usage: 15,234 / 500,000 characters (3.0%)

 Found 174 text elements across 20 slides
📊 Per-slide mode: 20 API requests

Translating slides  [####################################]  20/20
⚠️  [slide3.xml] Length: 44 → 61 (138.6%): Spot actions that trigger legal...

📦 Repacking PPTX...

✅ Translation complete: presentation_translated.pptx
📊 Final API Usage: 23,891 / 500,000 characters (4.8%)
```

## 🛠️ Development

```bash
# Install development dependencies
uv sync

# Run tests
uv run pytest tests/ -v

# Run tests with coverage
uv run pytest tests/ --cov=src/pptx_translator --cov-report=term-missing

# Format code
black src/ tests/

# Lint
ruff check src/ tests/
```

## 🤝 Alternative Translation Engines

While this tool uses DeepL API, you can easily adapt it to use:

- **Argos Translate** (offline, open source)
- **LibreTranslate** (self-hosted)
- **Meta NLLB** (ML model, 200+ languages)
- **OpenAI/Anthropic APIs** (high quality, but more expensive)

Just replace the `translator.py` module with your preferred engine.

## 📝 Notes

- **DeepL Free API**: 500,000 chars/month is usually enough for 50-100 presentations
- **Layout preservation**: Works best when length ratio stays under 1.3x
- **Media files**: Images, charts, and embedded objects are preserved unchanged
- **Glossaries**: For consistent terminology, you can extend with DeepL glossary API

## ⚠️ Limitations

- Very long text expansions (>30%) may still break layouts
- Some formatting edge cases might need manual adjustment
- DeepL quality depends on language pair (EN↔DE is excellent)
- API rate limits apply (usually not an issue)

## 📄 License

MIT License - feel free to use and modify

## 🙏 Credits

- DeepL API for excellent translation quality
- python-pptx for PPTX format documentation
- lxml for XML processing
- click for CLI framework
