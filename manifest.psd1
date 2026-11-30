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
