"""CLI for PPTX Translator."""

import os
import sys
import time
from pathlib import Path
import click
from dotenv import load_dotenv

from .pptx_handler import PPTXHandler
from .translator import DeepLTranslator


# Load environment variables from .env file
load_dotenv()


@click.group()
@click.version_option()
def cli():
    """
    PPTX Translator - Translate PowerPoint files while preserving layout.
    
    This tool translates PPTX files using DeepL API with intelligent length
    optimization to prevent layout breaks caused by text expansion (e.g., EN→DE).
    """
    pass


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option(
    '--output', '-o',
    type=click.Path(),
    help='Output file path (default: input_translated.pptx)'
)
@click.option(
    '--source-lang', '-s',
    default='EN',
    help='Source language code (e.g., EN, DE, FR)'
)
@click.option(
    '--target-lang', '-t',
    required=True,
    help='Target language code (e.g., DE, EN, FR)'
)
@click.option(
    '--api-key',
    envvar='DEEPL_API_KEY',
    help='DeepL API key (or set DEEPL_API_KEY env var)'
)
@click.option(
    '--dry-run',
    is_flag=True,
    help='Show what would be translated without actually translating'
)
@click.option(
    '--delay',
    default=0.1,
    type=float,
    help='Delay between translations in seconds (default: 0.1)'
)
@click.option(
    '--bulk-mode/--per-slide',
    default=True,
    help='Translate entire document in one request (default: yes, best quality)'
)
@click.option(
    '--context',
    type=click.Choice(['general', 'formal', 'legal', 'technical'], case_sensitive=False),
    default='formal',
    help='Translation context for better quality (default: formal)'
)
def translate(
    input_file,
    output,
    source_lang,
    target_lang,
    api_key,
    dry_run,
    delay,
    bulk_mode,
    context
):
    """
    Translate a PPTX file from source language to target language.
    
    Example:
        pptx-translate translate presentation.pptx -t DE
        pptx-translate translate slides.pptx -s EN -t FR -o output.pptx
    """
    # Validate API key
    if not api_key and not dry_run:
        click.echo(
            click.style(
                "❌ Error: DEEPL_API_KEY not set. Please:\n"
                "  1. Get free API key: https://www.deepl.com/pro-api\n"
                "  2. Set environment variable: export DEEPL_API_KEY=your_key\n"
                "  3. Or create .env file with: DEEPL_API_KEY=your_key",
                fg='red'
            ),
            err=True
        )
        sys.exit(1)
    
    # Determine output path
    if not output:
        input_path = Path(input_file)
        output = input_path.parent / f"{input_path.stem}_translated.pptx"
    
    output = Path(output)
    
    click.echo(f"📄 Input:  {input_file}")
    click.echo(f"📄 Output: {output}")
    click.echo(f"🌐 Translation: {source_lang} → {target_lang}")
    click.echo(f"📝 Context: {context.title()}")
    click.echo()
    
    # Initialize translator
    translator = None
    if not dry_run:
        try:
            translator = DeepLTranslator(api_key)
            
            # Show usage
            usage = translator.get_usage()
            click.echo(
                f"📊 API Usage: {usage['character_count']:,} / "
                f"{usage['character_limit']:,} characters "
                f"({usage['percentage_used']:.1f}%)"
            )
            click.echo()
        except Exception as e:
            click.echo(click.style(f"❌ Error initializing translator: {e}", fg='red'), err=True)
            sys.exit(1)
    
    # Process PPTX
    try:
        with PPTXHandler(input_file) as pptx:
            # Get texts grouped by slide
            texts_by_slide = pptx.get_texts_by_slide()
            total_slides = len(texts_by_slide)
            total_texts = sum(len(texts) for texts in texts_by_slide.values())
            
            click.echo(f"📝 Found {total_texts} text elements across {total_slides} slides")
            
            if bulk_mode:
                click.echo(f"📊 Bulk mode: 1 API request for entire document (best quality!)")
            else:
                click.echo(f"📊 Per-slide mode: {total_slides} API requests")
            
            click.echo()
            
            if dry_run:
                click.echo("🔍 Dry run - showing first 10 texts:")
                count = 0
                for slide_file, slide_texts in list(texts_by_slide.items())[:3]:
                    slide_name = slide_file.name
                    for xpath, text, _, _ in slide_texts[:10]:
                        count += 1
                        preview = text[:50] + "..." if len(text) > 50 else text
                        click.echo(f"  {count}. [{slide_name}] {preview}")
                        if count >= 10:
                            break
                    if count >= 10:
                        break
                
                if total_texts > 10:
                    click.echo(f"  ... and {total_texts - 10} more")
                return
            
            # Bulk mode: Translate entire document in ONE request
            if bulk_mode:
                click.echo("🚀 Translating entire document...")
                
                try:
                    # Prepare data structure: list of text lists per slide
                    slides_text_data = []
                    for slide_file, slide_texts in texts_by_slide.items():
                        text_strings = [text for _, text, _, _ in slide_texts]
                        slides_text_data.append(text_strings)
                    
                    # Translate everything in ONE API call!
                    translated_slides = translator.translate_entire_document(
                        slides_text_data,
                        source_lang=source_lang,
                        context=context,
                        target_lang=target_lang
                    )
                    
                    # Update all slides with translated texts
                    for (slide_file, slide_texts), translated_texts in zip(texts_by_slide.items(), translated_slides):
                        for (xpath, original_text, _, _), translated_text in zip(slide_texts, translated_texts):
                            pptx.update_text(slide_file, xpath, translated_text)
                            
                            # Warn about significant length changes for longer texts only
                            if len(original_text) > 30:  # Only warn for texts longer than 30 chars
                                length_ratio = len(translated_text) / len(original_text) if original_text else 1.0
                                if length_ratio > 1.3:
                                    click.echo(
                                        f"⚠️  [{slide_file.name}] Length: {len(original_text)} → "
                                        f"{len(translated_text)} ({length_ratio:.1%}): {original_text[:40]}..."
                                    )
                    
                    click.echo("✅ Translation complete!")
                    
                except Exception as e:
                    click.echo(click.style(f"❌ Bulk translation failed: {e}", fg='red'), err=True)
                    click.echo("Tip: Try --per-slide mode for large documents", err=True)
                    sys.exit(1)
            
            else:
                # Per-slide mode: Translate slides individually
                slide_items = list(texts_by_slide.items())
                with click.progressbar(
                    slide_items,
                    label='Translating slides',
                    show_pos=True,
                    item_show_func=lambda x: x[0].name if x else ""
                ) as bar:
                    for slide_file, slide_texts in bar:
                        try:
                            # Add small delay between slides
                            if delay > 0:
                                time.sleep(delay)
                            
                            # Extract just the text strings for context-aware translation
                            text_strings = [text for _, text, _, _ in slide_texts]
                            
                            # Translate all texts as ONE context string for better quality!
                            # This combines texts with newlines so DeepL sees full context
                            translated_texts = translator.translate_slide_context(
                                text_strings,
                                source_lang=source_lang,
                                target_lang=target_lang,
                                context=context
                            )
                            
                            # Update all texts in the slide
                            for (xpath, original_text, _, _), translated_text in zip(slide_texts, translated_texts):
                                pptx.update_text(slide_file, xpath, translated_text)
                                
                                # Warn about significant length changes for longer texts only
                                if len(original_text) > 30:  # Only warn for texts longer than 30 chars
                                    length_ratio = len(translated_text) / len(original_text) if original_text else 1.0
                                    if length_ratio > 1.3:
                                        click.echo(
                                            f"\n⚠️  [{slide_file.name}] Length: {len(original_text)} → "
                                            f"{len(translated_text)} ({length_ratio:.1%}): {original_text[:40]}...",
                                            err=True
                                        )
                        
                        except Exception as e:
                            click.echo(
                                f"\n❌ Error translating slide {slide_file.name}: {e}",
                                err=True
                            )
                            # Continue with next slide
            
            # Repack PPTX
            click.echo()
            click.echo("📦 Repacking PPTX...")
            pptx.repack(output)
            
            click.echo()
            click.echo(click.style(f"✅ Translation complete: {output}", fg='green'))
            
            # Show final usage
            final_usage = translator.get_usage()
            click.echo(
                f"📊 Final API Usage: {final_usage['character_count']:,} / "
                f"{final_usage['character_limit']:,} characters "
                f"({final_usage['percentage_used']:.1f}%)"
            )
    
    except Exception as e:
        click.echo(click.style(f"❌ Error: {e}", fg='red'), err=True)
        sys.exit(1)


@cli.command()
@click.option(
    '--api-key',
    envvar='DEEPL_API_KEY',
    required=True,
    help='DeepL API key (or set DEEPL_API_KEY env var)'
)
def languages(api_key):
    """Show supported languages for translation."""
    try:
        translator = LengthOptimizedTranslator(api_key)
        langs = translator.get_supported_languages()
        
        click.echo("📚 Supported Source Languages:")
        for lang in langs['source']:
            click.echo(f"  {lang['code']:6} - {lang['name']}")
        
        click.echo()
        click.echo("🎯 Supported Target Languages:")
        for lang in langs['target']:
            click.echo(f"  {lang['code']:6} - {lang['name']}")
    
    except Exception as e:
        click.echo(click.style(f"❌ Error: {e}", fg='red'), err=True)
        sys.exit(1)


@cli.command()
@click.option(
    '--api-key',
    envvar='DEEPL_API_KEY',
    required=True,
    help='DeepL API key (or set DEEPL_API_KEY env var)'
)
def usage(api_key):
    """Show current API usage statistics."""
    try:
        translator = LengthOptimizedTranslator(api_key)
        usage_stats = translator.get_usage()
        
        click.echo("📊 DeepL API Usage:")
        click.echo(f"  Characters used: {usage_stats['character_count']:,}")
        click.echo(f"  Character limit: {usage_stats['character_limit']:,}")
        click.echo(f"  Percentage used: {usage_stats['percentage_used']:.2f}%")
        
        remaining = usage_stats['character_limit'] - usage_stats['character_count']
        click.echo(f"  Remaining:       {remaining:,}")
    
    except Exception as e:
        click.echo(click.style(f"❌ Error: {e}", fg='red'), err=True)
        sys.exit(1)


if __name__ == '__main__':
    cli()
