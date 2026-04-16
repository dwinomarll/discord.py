# Ultron - Notion-ChatGPT Discord Bot

A powerful Discord bot that integrates Notion content with multiple AI brains (Claude Sonnet 4.6, ChatGPT) to provide intelligent, context-aware responses.

## 🧠 Architecture

**Ultron Crew Components:**
- **Heavy Brain**: Claude Sonnet 4.6 (primary) with ChatGPT fallback
- **Local Brain**: Support for local models (extensible)
- **Subagents**: Dr. Elena Vasquez PhD (psychology), Emergence (topic crystallization)
- **Bridge**: Notion → Discord → AI pipeline

## ✨ Features

- 📄 **Notion Integration**: Pull content from Notion pages as context
- 🤖 **Multi-Brain AI**: Primary/fallback system with Claude and ChatGPT
- 📋 **Template System**: Customizable response templates for different use cases
- ⚡ **Async Operations**: Non-blocking operations for better performance
- 💬 **Dual Command Support**: Slash commands (`/ask`) and prefix commands (`!ask`)
- 🧬 **Subagent Templates**: Pre-configured templates for Dr. Elena and Emergence
- 🔄 **Smart Caching**: 5-minute cache for Notion pages to reduce API calls

## 📦 Installation

### 1. Install Dependencies

```bash
pip install discord.py notion-client openai anthropic python-dotenv aiohttp
```

Or use the requirements file:

```bash
pip install -r notion_bot_requirements.txt
```

### 2. Setup API Keys

#### Discord Bot
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to "Bot" section and create a bot
4. Copy the bot token
5. Enable "Message Content Intent" under Privileged Gateway Intents
6. Invite the bot to your server with OAuth2 URL Generator (scopes: `bot`, `applications.commands`)

#### Notion Integration
1. Go to [Notion Integrations](https://www.notion.so/my-integrations)
2. Create a new integration
3. Copy the integration token
4. Share your Notion page(s) with the integration

#### AI APIs
- **Claude (Anthropic)**: Get API key from [Anthropic Console](https://console.anthropic.com/)
- **ChatGPT (OpenAI)**: Get API key from [OpenAI Platform](https://platform.openai.com/api-keys)

### 3. Configure Environment

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```bash
DISCORD_TOKEN=your_discord_bot_token
NOTION_TOKEN=secret_your_notion_integration_token
DEFAULT_NOTION_PAGE_ID=your_default_page_id

PRIMARY_BRAIN=claude
FALLBACK_BRAIN=chatgpt

OPENAI_API_KEY=sk-your_openai_key
ANTHROPIC_API_KEY=sk-ant-your_anthropic_key

BOT_PREFIX=!
```

### 4. Customize Templates (Optional)

Edit `templates.json` to customize response templates:

```json
{
  "custom_template": "Your custom instructions here..."
}
```

## 🚀 Usage

### Start the Bot

```bash
python notion_chatgpt_bot.py
```

### Discord Commands

#### Slash Commands

**`/ask <question> [page_id] [template]`**
- Ask Ultron a question with optional Notion context
- `question`: Your question (required)
- `page_id`: Notion page ID for context (optional)
- `template`: Template name to use (optional)

```
/ask What are the key points? page_id:abc123 template:summary
```

**`/notion <page_id>`**
- Fetch and display raw content from a Notion page
- `page_id`: Notion page ID (required)

```
/notion abc123def456
```

**`/templates`**
- List all available response templates

```
/templates
```

#### Prefix Commands

**`!ask <question>`**
- Ask a question using the default Notion page (if configured)

```
!ask What is the project timeline?
```

## 📋 Available Templates

### Core Templates

- **default**: General AI assistant responses
- **summary**: Concise summaries with bullet points
- **qa**: Strict question-answering from context only
- **creative**: Creative elaboration on context
- **technical**: Technical precision with code examples
- **eli5**: Simple explanations for beginners
- **professional**: Business-oriented, formal responses

### Ultron Crew Templates

- **dr_elena**: Psychology expert with attachment theory focus
- **emergence**: Topic crystallization and pattern identification
- **ultron_crew**: Multi-brain collaborative response

## 🔧 Configuration Options

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DISCORD_TOKEN` | ✅ | - | Discord bot token |
| `NOTION_TOKEN` | ✅ | - | Notion integration token |
| `DEFAULT_NOTION_PAGE_ID` | ❌ | - | Default page for context |
| `PRIMARY_BRAIN` | ❌ | `claude` | Primary AI brain (`claude` or `chatgpt`) |
| `FALLBACK_BRAIN` | ❌ | `chatgpt` | Fallback AI brain |
| `OPENAI_API_KEY` | ⚠️ | - | OpenAI API key (required if using ChatGPT) |
| `ANTHROPIC_API_KEY` | ⚠️ | - | Anthropic API key (required if using Claude) |
| `BOT_PREFIX` | ❌ | `!` | Command prefix for text commands |
| `TEMPLATE_FILE` | ❌ | `templates.json` | Path to templates file |

⚠️ At least one AI API key (OpenAI or Anthropic) is required.

### Template File Structure

```json
{
  "template_name": "Template instructions and context...",
  "another_template": "More instructions..."
}
```

## 📖 Examples

### Example 1: Summary with Notion Context

```
/ask Summarize the meeting notes page_id:abc123 template:summary
```

Response includes a concise summary of the Notion page content.

### Example 2: Psychology Consultation

```
/ask How do I handle attachment issues in my team? template:dr_elena
```

Response uses Dr. Elena Vasquez's psychology expertise.

### Example 3: Technical Question

```
/ask How does the authentication flow work? page_id:abc123 template:technical
```

Response provides technical details from the Notion page.

### Example 4: Quick Question (Prefix)

```
!ask What's the status of the project?
```

Uses default page and default template for quick queries.

## 🏗️ Architecture Details

### Service Layers

1. **NotionService**: Handles Notion API calls, caching, and text extraction
2. **AIBrainService**: Manages multiple AI providers with fallback logic
3. **UltronBot**: Main bot class coordinating services and commands
4. **NotionCommands**: Command cog handling Discord interactions

### Data Flow

```
Discord User → Command → Notion Fetch → AI Processing → Response
                   ↓
            Templates + Context
                   ↓
            Primary Brain (Claude)
                   ↓ (on error)
           Fallback Brain (ChatGPT)
```

### Caching Strategy

- Notion pages cached for 5 minutes
- Reduces API calls and improves response time
- Automatic cache invalidation on timeout

## 🔒 Security Best Practices

1. **Never commit `.env` file** - Keep API keys secret
2. **Use environment variables** - Don't hardcode credentials
3. **Limit bot permissions** - Only grant necessary Discord permissions
4. **Rotate API keys** - Periodically update your keys
5. **Monitor usage** - Watch for unusual API activity
6. **Rate limiting** - Respect API rate limits (built-in)

## 🐛 Troubleshooting

### Bot doesn't respond to slash commands

- Ensure bot has `applications.commands` scope
- Run `await tree.sync()` to sync commands
- Check bot permissions in your Discord server

### "notion-client not installed" error

```bash
pip install notion-client
```

### "At least one AI API key required" error

Set either `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in your `.env` file.

### Notion page access denied

Share your Notion page with the integration:
1. Open the Notion page
2. Click "Share" → "Invite"
3. Select your integration

### Rate limiting errors

The bot includes basic rate limiting, but if you hit API limits:
- Increase cache timeout
- Use default page to reduce Notion API calls
- Consider implementing user-level rate limiting

## 🚦 Extending the Bot

### Adding New Templates

Edit `templates.json`:

```json
{
  "my_template": "Custom instructions for my use case..."
}
```

### Adding Local Model Support

Extend `AIBrainService._call_local()` method:

```python
async def _call_local(self, prompt: str) -> str:
    # Add your local model integration (Ollama, etc.)
    pass
```

### Adding New Commands

Create new commands in `NotionCommands` cog:

```python
@app_commands.command(name='custom')
async def custom_command(self, interaction: discord.Interaction):
    # Your custom logic
    pass
```

### Adding More Subagents

Create specialized templates in `templates.json` and reference them:

```json
{
  "agent_name": "You are [Agent Name], specialized in [expertise]..."
}
```

## 📝 License

This example is part of discord.py examples and follows the same license as discord.py.

## 🤝 Contributing

Improvements and suggestions welcome! This bot is designed to be extensible.

## 📚 Resources

- [discord.py Documentation](https://discordpy.readthedocs.io/)
- [Notion API Documentation](https://developers.notion.com/)
- [OpenAI API Documentation](https://platform.openai.com/docs/)
- [Anthropic API Documentation](https://docs.anthropic.com/)

## 🎯 Roadmap / Future Enhancements

- [ ] Database support for conversation history
- [ ] Multi-page Notion queries
- [ ] Voice integration (AirPods/Omi pipeline)
- [ ] Webhook support for real-time Notion updates
- [ ] Telegram bridge integration
- [ ] Local model (Ollama/Jetson) integration
- [ ] Persistent conversation context
- [ ] User preference system
- [ ] Advanced error recovery
- [ ] Metrics and monitoring dashboard

---

**Built for Ultron Crew** 🤍🔥  
*Heavy Brain × Local Brain × Subagents*
