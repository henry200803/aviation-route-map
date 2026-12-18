# Security · 安全

Keep `AVIATION_EDGE_API_KEY` in an environment variable or in the untracked `.env.local`. Never prefix a credential with `VITE_`, paste it into an issue, print a request URL or pass it as a command-line argument. Revoke and replace a disclosed key with the provider. The website never needs the credential.

The development server binds to the loopback interface. The Pages workflow publishes only the checked `dist/` directory. Keep credentials, local configuration, temporary files and diagnostic logs out of commits and releases. Review [data licenses](DATA_LICENSES.md) before redistribution.

Report reproducible defects through a private maintainer channel, using synthetic values and the smallest failing input. Avoid real credentials, raw commercial responses or aircraft identifiers.

凭据只能放在本地环境中。开发服务器默认仅监听本机。安全问题请私下联系维护者，附最小复现步骤和脱敏示例。
