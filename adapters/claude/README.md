# Claude Code

    # PowerShell
    New-Item -ItemType Junction -Path $HOME\.claude\skills\antialgorithm-personal -Target <repo>
    # POSIX
    ln -s <repo> ~/.claude/skills/antialgorithm-personal

The skill name differs from upstream `antialgorithm`, so both can be installed. Not tested as an installed skill.
