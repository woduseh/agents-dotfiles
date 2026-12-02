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
            Name       = 'Agent doctor CLI'
            Home       = 'bin/agent-doctor.ps1'
            Repository = 'scripts/agent-doctor.ps1'
        }
        @{
            Name       = 'Project Node runner CLI'
            Home       = 'bin/repo-run.ps1'
            Repository = 'scripts/repo-run.ps1'
        }
        @{
            Name       = 'Shared agent CLI helpers'
            Home       = 'bin/agent-tools-common.ps1'
            Repository = 'scripts/agent-tools-common.ps1'
        }
        @{
            Name       = 'fast-search CLI script'
            Home       = 'bin/fast-search.py'
            Repository = 'scripts/bin/fast-search.py'
        }
        @{
            Name       = 'fast-search cmd wrapper'
            Home       = 'bin/fast-search.cmd'
            Repository = 'scripts/bin/fast-search.cmd'
        }
        @{
            Name       = 'fast-find CLI script'
            Home       = 'bin/fast-find.py'
            Repository = 'scripts/bin/fast-find.py'
        }
        @{
            Name       = 'fast-find cmd wrapper'
            Home       = 'bin/fast-find.cmd'
            Repository = 'scripts/bin/fast-find.cmd'
        }
        @{
            Name       = 'repo-map CLI script'
            Home       = 'bin/repo-map.py'
            Repository = 'scripts/bin/repo-map.py'
        }
        @{
            Name       = 'repo-map cmd wrapper'
            Home       = 'bin/repo-map.cmd'
            Repository = 'scripts/bin/repo-map.cmd'
        }
        @{
            Name       = 'wt-init CLI script'
            Home       = 'bin/wt-init.py'
            Repository = 'scripts/bin/wt-init.py'
        }
        @{
            Name       = 'wt-init cmd wrapper'
            Home       = 'bin/wt-init.cmd'
            Repository = 'scripts/bin/wt-init.cmd'
        }
        @{
            Name       = 'gh-ship CLI script'
            Home       = 'bin/gh-ship.py'
            Repository = 'scripts/bin/gh-ship.py'
        }
        @{
            Name       = 'gh-ship cmd wrapper'
            Home       = 'bin/gh-ship.cmd'
            Repository = 'scripts/bin/gh-ship.cmd'
        }
        @{
            Name       = 'uimori-oracle-sql CLI script'
            Home       = 'bin/uimori-oracle-sql.py'
            Repository = 'scripts/bin/uimori-oracle-sql.py'
        }
        @{
            Name       = 'uimori-oracle-sql cmd wrapper'
            Home       = 'bin/uimori-oracle-sql.cmd'
            Repository = 'scripts/bin/uimori-oracle-sql.cmd'
        }
        @{
            Name       = 'ps-run CLI script'
            Home       = 'bin/ps-run.py'
            Repository = 'scripts/bin/ps-run.py'
        }
        @{
            Name       = 'ps-run cmd wrapper'
            Home       = 'bin/ps-run.cmd'
            Repository = 'scripts/bin/ps-run.cmd'
        }
        @{
            Name       = 'agy-fast PS1 implementation'
            Home       = 'bin/agy-fast-impl.ps1'
            Repository = 'scripts/bin/agy-fast-impl.ps1'
        }
        @{
            Name       = 'agy-fast cmd wrapper'
            Home       = 'bin/agy-fast.cmd'
            Repository = 'scripts/bin/agy-fast.cmd'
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
