# Publish the extracted project to a new private repository. No destructive pushes.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Check-Exit([string]$action) {
    if ($LASTEXITCODE -ne 0) { throw "$action failed (exit $LASTEXITCODE)." }
}
$ghCommand = Get-Command gh.exe -ErrorAction SilentlyContinue
if ($ghCommand) { $gh = $ghCommand.Source } else {
    $gh = Join-Path $env:ProgramFiles 'GitHub CLI\gh.exe'
    if (!(Test-Path $gh)) { throw 'GitHub CLI not found. Install GitHub CLI first.' }
}
if (!(Get-Command git.exe -ErrorAction SilentlyContinue)) { throw 'Git is required.' }
# Unlike the first project's script, there is no repo-view probe for a nonexistent repository.
$owner = (& $gh api user --jq '.login')
Check-Exit 'GitHub authentication check'
$owner = $owner.Trim()
if ($owner -ne 'satishvepuri') { throw "Signed in as $owner, expected satishvepuri." }
$repo = "$owner/personal-finance-cash-flow-analysis"
$uid = (& $gh api user --jq '.id').Trim(); Check-Exit 'GitHub user lookup'
& $gh auth setup-git; Check-Exit 'Git credential setup'
if (!(Test-Path .git)) { git init -b main; Check-Exit 'Git init' }
git config user.name $owner; Check-Exit 'Git username'
git config user.email "$uid+$owner@users.noreply.github.com"; Check-Exit 'Git email'
$branch = (git branch --show-current).Trim(); Check-Exit 'Branch lookup'
if ($branch -ne 'main') { throw 'Expected main branch; no automatic branch changes.' }
git add --all; Check-Exit 'Git add'
$changes = git status --porcelain; Check-Exit 'Git status'
if ($changes) { git commit -m 'Add personal finance and cash flow analytics project'; Check-Exit 'Git commit' }
$remotes = @(git remote); Check-Exit 'Git remote check'
if ($remotes -contains 'origin') {
    $remote = (git remote get-url origin).Trim(); Check-Exit 'Origin URL lookup'
    if ($remote -notin @("https://github.com/$repo", "https://github.com/$repo.git", "git@github.com:$repo.git")) { throw 'Origin points to another repository; refusing to push.' }
    git push -u origin main; Check-Exit 'Git push'
} else {
    & $gh repo create $repo --private --source=. --remote=origin --push
    Check-Exit 'Repository creation and push (if the repo already exists, inspect it before retrying)'
}
$local = (git rev-parse HEAD).Trim(); Check-Exit 'Local commit check'
$remoteCommit = (& $gh api "repos/$repo/commits/main" --jq '.sha').Trim(); Check-Exit 'Remote commit check'
if ($local -ne $remoteCommit) { throw 'Remote main does not match local commit.' }
& $gh repo view $repo --json name,url,visibility; Check-Exit 'Repository verification'
Write-Host "Verified remote commit: $remoteCommit" -ForegroundColor Green
Write-Host "Project published: https://github.com/$repo" -ForegroundColor Green
