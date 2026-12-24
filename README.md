# URL Shortener Manager

Manage short links from a local web interface or the terminal. Each link lives
in its own folder as a static HTML redirect. You can version these files in Git
and publish them on a static web host.

For example, creating the shortcode `docs` for `https://docs.python.org/3/`
writes `docs/index.html`. Once you publish the folder, visitors to
`https://go.example.com/docs/` are redirected to the Python documentation.

## Quick start

You'll need Python 3.10 or later and an interactive terminal. The manager uses
only the Python standard library.

1. Choose an existing folder for your redirects. For a fresh start, create an
   empty folder outside the manager's source directory.
2. In [ui.py](ui.py), replace the hardcoded path in the first `return` of
   `getFolderPath()` with your folder path. To choose a folder at each launch,
   remove that first `return` so the existing input prompt runs.
3. In [MAGIC_NUMBERS.py](MAGIC_NUMBERS.py), set `ROOT_DOMAIN` to your public
   hostname, such as `go.example.com`. This controls the short URLs shown in both interfaces.
4. From the project directory, run `python3 main.py`.
5. Set and confirm a login secret in the terminal. Both entries are hidden.
6. Open [the local manager](http://127.0.0.1:9999/) and sign in with that secret.

Keep the terminal open while using the web interface. Press **Ctrl+C** at the
terminal menu to stop both interfaces.

## Manage links

Both interfaces write to the same folder immediately. Refresh the browser
after making changes in the terminal.

| Task | Web interface | Terminal menu |
| --- | --- | --- |
| Create a link | Enter a destination URL and select **Create** | 1 |
| Change a destination | **Edit** → **Save destination** | 2 |
| Delete a link | **Edit** → type the shortcode → **Delete link** | 3 |
| Rename a shortcode | **Edit** → **Rename** | 4 |
| List links and destinations | Clear the search field | 5 |
| Find a link | Search by shortcode or destination | 6 for an exact shortcode |

Use a full HTTP or HTTPS destination. For a random shortcode, leave the
web form's shortcode field empty or enter `ran` in the terminal. A blank
shortcode in the terminal cancels creation.

By default, shortcodes accept letters, digits, hyphens and underscores.
[ALLOWED_CHARS.py](ALLOWED_CHARS.py) controls the character set.
[LINK_BLACKLIST.py](LINK_BLACKLIST.py) reserves names such as `style` and
`index`, along with the numbers 0 through 99.

## Web login

Set a new secret each time you start the manager. The manager keeps a salted
hash in memory for that run. To reset a forgotten secret, restart the manager.

Only one browser session can be active at a time. Signing in again, selecting
**Sign out**, or restarting the manager invalidates the previous session.
The terminal menu remains available after you sign out.

### Access from another device

On a trusted network, replace `127.0.0.1` with the computer's private IPv4
address, for example `http://192.168.1.42:9999/`. Use the numeric address
and allow incoming connections through the computer's firewall if needed.
The server listens on all IPv4 interfaces and accepts connections only when
both addresses are loopback or private (10/8, 172.16/12, 192.168/16).

**HTTP does not encrypt the login secret or session cookie.** Use a dedicated
secret and avoid public networks and port forwarding. If port
`9999` is busy, change `WEB_SERVER_PORT` in [MAGIC_NUMBERS.py](MAGIC_NUMBERS.py)
and open the address printed at startup.

## Publish redirects

**Changes stay local until you publish the redirect folder.** The admin server
serves the management interface only.

1. Review the changed files in your redirect folder.
2. Deploy that folder to a static host that serves `index.html` for directory
   URLs. Include removals when publishing renamed or deleted links.
3. Open the public short URL and verify the final destination.

The manager reads the destination from the first line of each
`<shortcode>/index.html`. Creating a link or editing its destination writes
the entire file using [linktemplate.html](linktemplate.html). If you edit
files by hand, keep the first line and the HTML refresh destination in sync.
Back up custom HTML before editing a link through the manager.

## License

[GNU General Public License](LICENSE), Copyright © 2026-2027 Julia Prickartz
