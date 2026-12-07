@{
    Files = @(
        @{
            Name       = 'Codex global instructions'
            Home       = '.codex/AGENTS.md'
            Repository = 'config/codex/AGENTS.md'
        }
        @{
            Name       = 'Claude global instructions'
            Home       = '.claude/CLAUDE.md'
            Repository = 'config/claude/CLAUDE.md'
        }
        @{
            Name       = 'Claude advisor subagent'
            Home       = '.claude/agents/advisor.md'
            Repository = 'config/claude/agents/advisor.md'
        }
        @{
            Name       = 'Antigravity global instructions'
            Home       = '.gemini/GEMINI.md'
            Repository = 'config/antigravity/GEMINI.md'
        }
        @{
            Name       = 'wt-init CLI script'
            Home       = 'bin/wt-init.py'
            Repository = 'scripts/bin/wt-init.py'
        }
        @{
            Name       = 'gh-ship CLI script'
            Home       = 'bin/gh-ship.py'
            Repository = 'scripts/bin/gh-ship.py'
        }
        @{
            Name       = 'uimori-oracle-sql CLI script'
            Home       = 'bin/uimori-oracle-sql.py'
            Repository = 'scripts/bin/uimori-oracle-sql.py'
        }
    )

    Directories = @()

    SkillSourceRoot   = '.agents/skills'
    SkillInstallRoots = @(
        '.agents/skills'
        '.claude/skills'
        '.gemini/config/skills'
    )

    Skills = @('pre-compact', 'writing-for-readers', 'release-suite')

    # Keep removal entries so machines that missed earlier syncs also uninstall them.
    RemovedSkills = @(
        'codebase-design'
        'commit-context'
        'creative-lore-consolidation'
        'creative-worldbuilding'
        'creative-writing'
        'delegate-research'
        'engineering-review'
        'explain-with-artifacts'
        'project-docs'
        'prompt-engineering'
        'release-prep'
        'test-audit'
        'work-continuity'
    )

    RemovedPaths = @(
        '.claude/guides'
        'bin/agent-doctor.ps1'
        'bin/repo-run.ps1'
        'bin/agent-tools-common.ps1'
        'bin/fast-search.py'
        'bin/fast-search.cmd'
        'bin/fast-search.exe'
        'bin/fast-find.py'
        'bin/fast-find.cmd'
        'bin/fast-find.exe'
        'bin/repo-map.py'
        'bin/repo-map.cmd'
        'bin/repo-map.exe'
        'bin/agy-fast-impl.ps1'
        'bin/agy-fast.cmd'
        'bin/ps-run.py'
        'bin/ps-run.cmd'
        'bin/wt-init.cmd'
        'bin/gh-ship.cmd'
        'bin/uimori-oracle-sql.cmd'
    )

    AntigravityHooks      = '.gemini/config/hooks.json'
    ClaudeSettings        = '.claude/settings.json'
    ClaudePermissionRules = @{
        Deny = @(
            'Read(~/.ssh/id_*)'
            'Read(~/.ssh/*.pem)'
            'Read(~/.codex/auth.json)'
            'Read(~/.claude/.credentials.json)'
        )
        Ask  = @(
            'Bash(git push *--force*)'
            'Bash(git push -f*)'
            'Bash(git push * -f*)'
            'Bash(gh pr merge *--admin*)'
            'Bash(gh release create *)'
            'Bash(npm publish *)'
            'PowerShell(git push *--force*)'
            'PowerShell(git push -f*)'
            'PowerShell(git push * -f*)'
            'PowerShell(gh pr merge *--admin*)'
            'PowerShell(gh release create *)'
            'PowerShell(npm publish *)'
        )
    }
}
