# Contributing to Jeeves

Thank you for your interest in contributing to Jeeves! This document provides guidelines and instructions for contributing.

## 🎯 Ways to Contribute

- 🐛 **Bug Reports** - Report bugs and issues
- 💡 **Feature Requests** - Suggest new features
- 📝 **Documentation** - Improve docs and examples
- 🎨 **UI/UX** - Improve the interface
- 🔧 **Code** - Fix bugs or add features
- 🧪 **Testing** - Write and run tests

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Git
- A GitHub account

### Development Environment

1. **Fork the Repository**
   
   Click the "Fork" button on the GitHub repository page.

2. **Clone Your Fork**
   ```bash
   git clone https://github.com/YOUR-USERNAME/jeeves-client.git
   cd jeeves-client
   ```

3. **Set Up Remote**
   ```bash
   git remote add upstream https://github.com/ORIGINAL-USERNAME/jeeves-client.git
   ```

4. **Create a Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   .\venv\Scripts\activate   # Windows
   ```

5. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Making Changes

1. **Sync Your Fork**
   ```bash
   git fetch upstream
   git checkout main
   git merge upstream/main
   ```

2. **Create a Feature Branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make Your Changes**
   
   Follow the coding standards:
   - Use meaningful variable names
   - Add docstrings to functions
   - Keep functions small and focused
   - Write comments for complex logic

4. **Test Your Changes**
   ```bash
   # Run the application
   python jeeves_client.py
   
   # Test specific features
   python jeeves_client.py -l  # List devices
   ```

5. **Commit Your Changes**
   ```bash
   git add .
   git commit -m "Add: Brief description of your changes"
   ```

6. **Push to Your Fork**
   ```bash
   git push origin feature/your-feature-name
   ```

7. **Create a Pull Request**
   
   Go to GitHub and create a Pull Request from your branch.

## 📋 Pull Request Guidelines

- **One Feature per PR** - Keep pull requests focused
- **Update Documentation** - Update docs if needed
- **Test Your Code** - Ensure it works correctly
- **Follow Code Style** - Use consistent formatting
- **Clear Description** - Explain what and why

### PR Description Template

```markdown
## Description
Brief description of the changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe how you tested the changes

## Screenshots (if applicable)
Add screenshots to show changes

## Checklist
- [ ] Code follows project style
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] All tests pass
```

## 🏗️ Project Structure

```
jeeves-client/
├── jeeves_client.py     # Main application
├── requirements.txt     # Dependencies
├── README.md           # Project overview
├── CONTRIBUTING.md     # This file
├── docs/              # Documentation
│   ├── usage.md
│   ├── api.md
│   └── architecture.md
└── tests/             # Tests (to be added)
    ├── test_audio.py
    └── test_ui.py
```

## 💻 Coding Standards

### Python Style
- Follow PEP 8 guidelines
- Use type hints where appropriate
- Maximum line length: 100 characters

### Documentation
- Use docstrings for all public functions
- Comment complex logic
- Keep README up to date

### Git Commits
- Use clear, descriptive commit messages
- Reference issues in commits (e.g., "Fix #123")
- Keep commits atomic (one purpose per commit)

## 🧪 Testing

Coming soon! We plan to add:
- Unit tests for audio streaming
- UI tests for the interface
- Integration tests for the full workflow

## 📞 Questions?

- Open an issue for questions
- Check existing documentation
- Search existing issues

## 🤝 Code of Conduct

Be respectful and constructive. We're all here to make Jeeves better!

---

**Thank you for contributing! 🎩**
