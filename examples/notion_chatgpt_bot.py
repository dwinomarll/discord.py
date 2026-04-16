#!/usr/bin/env python3
"""
Notion-ChatGPT Discord Bot (Ultron Integration)
==============================================

A Discord bot that pulls information from Notion pages and uses ChatGPT
to generate responses based on custom templates.

Features:
- Fetch content from Notion pages
- Multiple AI brain support (Claude, ChatGPT, local models)
- Custom template system for responses
- Async operations for performance
- Slash commands and prefix commands support

Requirements:
- discord.py
- notion-client
- openai
- anthropic (optional, for Claude integration)
- python-dotenv
- aiohttp

Setup:
1. Create a .env file with your API keys (see .env.example)
2. Configure your templates in templates.json
3. Run: python notion_chatgpt_bot.py
"""

import os
import asyncio
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
import json

import discord
from discord import app_commands
from discord.ext import commands

try:
    from notion_client import AsyncClient as NotionClient
except ImportError:
    NotionClient = None

try:
    import openai
except ImportError:
    openai = None

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('UltronBot')


class NotionService:
    """Service for fetching content from Notion pages."""

    def __init__(self, token: str):
        if NotionClient is None:
            raise ImportError("notion-client not installed. Run: pip install notion-client")
        self.client = NotionClient(auth=token)
        self.cache: Dict[str, Any] = {}
        self.cache_timeout = 300  # 5 minutes

    async def get_page(self, page_id: str, use_cache: bool = True) -> Dict[str, Any]:
        """Fetch a Notion page by ID."""
        if use_cache and page_id in self.cache:
            cached_data, cached_time = self.cache[page_id]
            if (datetime.now() - cached_time).seconds < self.cache_timeout:
                logger.info(f"Using cached data for page {page_id}")
                return cached_data

        try:
            page = await self.client.pages.retrieve(page_id)
            blocks = await self.client.blocks.children.list(page_id)

            data = {
                'page': page,
                'blocks': blocks.get('results', []),
                'content': self._extract_text(blocks.get('results', []))
            }

            self.cache[page_id] = (data, datetime.now())
            logger.info(f"Fetched page {page_id} from Notion")
            return data

        except Exception as e:
            logger.error(f"Error fetching Notion page {page_id}: {e}")
            raise

    def _extract_text(self, blocks: List[Dict]) -> str:
        """Extract plain text from Notion blocks."""
        text_parts = []

        for block in blocks:
            block_type = block.get('type')
            if not block_type:
                continue

            block_content = block.get(block_type, {})

            # Handle different block types
            if 'rich_text' in block_content:
                for text_obj in block_content['rich_text']:
                    if 'plain_text' in text_obj:
                        text_parts.append(text_obj['plain_text'])
            elif 'title' in block_content:
                for text_obj in block_content['title']:
                    if 'plain_text' in text_obj:
                        text_parts.append(text_obj['plain_text'])

        return '\n'.join(text_parts)


class AIBrainService:
    """Multi-brain AI service supporting Claude, ChatGPT, and fallbacks."""

    def __init__(self, config: Dict[str, str]):
        self.config = config
        self.primary_brain = config.get('primary_brain', 'claude')
        self.fallback_brain = config.get('fallback_brain', 'chatgpt')

        # Initialize clients
        self.openai_client = None
        self.anthropic_client = None

        if openai and config.get('openai_api_key'):
            openai.api_key = config['openai_api_key']
            self.openai_client = openai

        if anthropic and config.get('anthropic_api_key'):
            self.anthropic_client = anthropic.Anthropic(
                api_key=config['anthropic_api_key']
            )

    async def generate_response(
        self,
        prompt: str,
        template: Optional[str] = None,
        context: Optional[str] = None,
        brain: Optional[str] = None
    ) -> str:
        """Generate AI response using specified brain or fallback chain."""
        brain = brain or self.primary_brain

        # Build the full prompt
        full_prompt = self._build_prompt(prompt, template, context)

        try:
            if brain == 'claude':
                return await self._call_claude(full_prompt)
            elif brain == 'chatgpt':
                return await self._call_chatgpt(full_prompt)
            else:
                raise ValueError(f"Unknown brain: {brain}")
        except Exception as e:
            logger.error(f"Error with {brain}: {e}")

            # Try fallback
            if brain != self.fallback_brain:
                logger.info(f"Falling back to {self.fallback_brain}")
                return await self.generate_response(
                    prompt, template, context, self.fallback_brain
                )
            raise

    def _build_prompt(
        self,
        prompt: str,
        template: Optional[str] = None,
        context: Optional[str] = None
    ) -> str:
        """Build the full prompt with template and context."""
        parts = []

        if template:
            parts.append(f"TEMPLATE:\n{template}\n")

        if context:
            parts.append(f"CONTEXT FROM NOTION:\n{context}\n")

        parts.append(f"USER QUERY:\n{prompt}")

        return '\n'.join(parts)

    async def _call_claude(self, prompt: str) -> str:
        """Call Claude API (Anthropic)."""
        if not self.anthropic_client:
            raise ValueError("Claude API key not configured")

        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}]
            )
        )

        return response.content[0].text

    async def _call_chatgpt(self, prompt: str) -> str:
        """Call ChatGPT API (OpenAI)."""
        if not self.openai_client:
            raise ValueError("OpenAI API key not configured")

        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.openai_client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2048
            )
        )

        return response.choices[0].message.content


class UltronBot(commands.Bot):
    """Discord bot integrating Notion and AI brains."""

    def __init__(self, config: Dict[str, Any]):
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(
            command_prefix=config.get('prefix', '!'),
            intents=intents,
            description='Ultron - Notion-powered AI assistant'
        )

        self.config = config
        self.notion = NotionService(config['notion_token'])
        self.ai = AIBrainService(config)
        self.templates = self._load_templates()

        logger.info("UltronBot initialized")

    def _load_templates(self) -> Dict[str, str]:
        """Load response templates from file."""
        template_file = self.config.get('template_file', 'templates.json')

        if os.path.exists(template_file):
            with open(template_file, 'r') as f:
                return json.load(f)

        # Default templates
        return {
            'default': 'You are Ultron, an AI assistant. Answer based on the provided context.',
            'summary': 'Summarize the following information concisely.',
            'qa': 'Answer the question based strictly on the provided context.',
            'creative': 'Use the context as inspiration to provide a creative response.'
        }

    async def setup_hook(self):
        """Setup commands and sync."""
        await self.add_cog(NotionCommands(self))
        await self.tree.sync()
        logger.info("Commands synced")

    async def on_ready(self):
        """Bot ready event."""
        logger.info(f'Logged in as {self.user} (ID: {self.user.id})')
        logger.info(f'Primary brain: {self.ai.primary_brain}')
        logger.info(f'Fallback brain: {self.ai.fallback_brain}')
        logger.info('------')


class NotionCommands(commands.Cog):
    """Commands for interacting with Notion and AI."""

    def __init__(self, bot: UltronBot):
        self.bot = bot

    @app_commands.command(name='ask')
    @app_commands.describe(
        question='Your question',
        page_id='Notion page ID (optional)',
        template='Template name (optional)'
    )
    async def ask(
        self,
        interaction: discord.Interaction,
        question: str,
        page_id: Optional[str] = None,
        template: Optional[str] = None
    ):
        """Ask Ultron a question, optionally with Notion context."""
        await interaction.response.defer(thinking=True)

        try:
            # Get Notion context if page_id provided
            context = None
            if page_id:
                page_data = await self.bot.notion.get_page(page_id)
                context = page_data['content']
            elif self.bot.config.get('default_page_id'):
                page_data = await self.bot.notion.get_page(
                    self.bot.config['default_page_id']
                )
                context = page_data['content']

            # Get template
            template_name = template or 'default'
            template_text = self.bot.templates.get(template_name)

            # Generate response
            response = await self.bot.ai.generate_response(
                prompt=question,
                template=template_text,
                context=context
            )

            # Create embed for response
            embed = discord.Embed(
                title='🧠 Ultron Response',
                description=response[:4000],  # Discord limit
                color=discord.Color.blue(),
                timestamp=datetime.now()
            )

            if page_id or self.bot.config.get('default_page_id'):
                embed.set_footer(text='Powered by Notion + AI')

            await interaction.followup.send(embed=embed)

        except Exception as e:
            logger.error(f"Error in ask command: {e}", exc_info=True)
            await interaction.followup.send(
                f'❌ Error: {str(e)}',
                ephemeral=True
            )

    @app_commands.command(name='notion')
    @app_commands.describe(page_id='Notion page ID to fetch')
    async def notion(self, interaction: discord.Interaction, page_id: str):
        """Fetch and display content from a Notion page."""
        await interaction.response.defer(thinking=True)

        try:
            page_data = await self.bot.notion.get_page(page_id)

            embed = discord.Embed(
                title='📄 Notion Page Content',
                description=page_data['content'][:4000],
                color=discord.Color.green(),
                timestamp=datetime.now()
            )

            embed.set_footer(text=f'Page ID: {page_id}')

            await interaction.followup.send(embed=embed)

        except Exception as e:
            logger.error(f"Error fetching Notion page: {e}", exc_info=True)
            await interaction.followup.send(
                f'❌ Error fetching page: {str(e)}',
                ephemeral=True
            )

    @app_commands.command(name='templates')
    async def templates(self, interaction: discord.Interaction):
        """List available response templates."""
        template_list = '\n'.join(
            f'• **{name}**: {desc[:100]}'
            for name, desc in self.bot.templates.items()
        )

        embed = discord.Embed(
            title='📋 Available Templates',
            description=template_list,
            color=discord.Color.purple()
        )

        await interaction.response.send_message(embed=embed)

    @commands.command(name='ask')
    async def ask_prefix(self, ctx: commands.Context, *, question: str):
        """Ask Ultron a question (prefix command version)."""
        async with ctx.typing():
            try:
                # Use default page if configured
                context = None
                if self.bot.config.get('default_page_id'):
                    page_data = await self.bot.notion.get_page(
                        self.bot.config['default_page_id']
                    )
                    context = page_data['content']

                # Generate response
                response = await self.bot.ai.generate_response(
                    prompt=question,
                    template=self.bot.templates.get('default'),
                    context=context
                )

                embed = discord.Embed(
                    title='🧠 Ultron Response',
                    description=response[:4000],
                    color=discord.Color.blue()
                )

                await ctx.reply(embed=embed)

            except Exception as e:
                logger.error(f"Error in ask command: {e}", exc_info=True)
                await ctx.reply(f'❌ Error: {str(e)}')


def load_config() -> Dict[str, Any]:
    """Load configuration from environment variables."""
    config = {
        'discord_token': os.getenv('DISCORD_TOKEN'),
        'notion_token': os.getenv('NOTION_TOKEN'),
        'openai_api_key': os.getenv('OPENAI_API_KEY'),
        'anthropic_api_key': os.getenv('ANTHROPIC_API_KEY'),
        'primary_brain': os.getenv('PRIMARY_BRAIN', 'claude'),
        'fallback_brain': os.getenv('FALLBACK_BRAIN', 'chatgpt'),
        'prefix': os.getenv('BOT_PREFIX', '!'),
        'default_page_id': os.getenv('DEFAULT_NOTION_PAGE_ID'),
        'template_file': os.getenv('TEMPLATE_FILE', 'templates.json'),
    }

    # Validate required fields
    if not config['discord_token']:
        raise ValueError("DISCORD_TOKEN not set")
    if not config['notion_token']:
        raise ValueError("NOTION_TOKEN not set")
    if not config['openai_api_key'] and not config['anthropic_api_key']:
        raise ValueError("At least one AI API key required (OpenAI or Anthropic)")

    return config


async def main():
    """Main entry point."""
    try:
        config = load_config()
        bot = UltronBot(config)

        async with bot:
            await bot.start(config['discord_token'])

    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    asyncio.run(main())
