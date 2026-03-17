# Project Notes

## Git Push Method

WSL SSH key (`~/.ssh/id_ed25519`) is passphrase-protected. To push, start the SSH agent with the passphrase in a single command chain:

```bash
printf '#!/bin/sh\necho 1208\n' > /tmp/ssh_pass.sh && chmod +x /tmp/ssh_pass.sh && eval "$(ssh-agent -s)" && DISPLAY=:0 SSH_ASKPASS=/tmp/ssh_pass.sh SSH_ASKPASS_REQUIRE=force ssh-add ~/.ssh/id_ed25519 2>&1 && cd "/mnt/c/Users/MariaDelMarMaiquez(C/agente2_demo/agente2_demo" && git push origin main 2>&1
```

This must all run in a single Bash invocation so the `SSH_AUTH_SOCK` environment variable stays in scope.
