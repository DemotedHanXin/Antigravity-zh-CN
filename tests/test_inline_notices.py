"""Verify linked UI wording while keeping original actions and text nodes."""
import unittest

from test_icon_repair import BROWSER, run_dom_check


FIXTURES = r"""
<div id="voice">Powered by Gemini Live · You can change this in <button data-action="settings"><span>Settings</span></button> later.</div>
<div id="mixed">Powered by Gemini Live · You can change this in <a href="#settings">设置</a> later.</div>
<div id="role">Powered by Gemini Live · You can change this in <span role="link" tabindex="0">Settings</span> later.</div>
<div id="span">Powered by Gemini Live · You can change this in <span class="settings"><span>Settings</span></span> later.</div>
<div id="terms"><span>By using this app, you agree to its </span><a href="https://example.test/terms?v=1#read" target="_blank" rel="noopener"><span>Terms of Service</span></a></div>
<div id="partial-terms">By using this app, you agree to its <a href="#terms">服务条款</a></div>
<div id="unknown">Powered by Gemini Live · You can change this in <a href="#custom">Settings</a> tomorrow.</div>
<pre><code id="code">Powered by Gemini Live · You can change this in <a href="#code">Settings</a> later.</code></pre>
<div contenteditable="true" id="editable">By using this app, you agree to its <a href="#editable">Terms of Service</a></div>
<div id="unrelated">later.</div>
<div id="ssh">No hosts in <code id="ssh-path">~/.ssh/config</code> yet. Type one above.</div>
<pre id="icon-repair-result"></pre>
"""

CHECKS = r"""
const voiceExpected = '由 Gemini Live 提供支持 · 您可以稍后在设置中更改。';
const termsExpected = '使用本应用即表示您同意其服务条款';
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const ensure = (condition, message) => { if (!condition) throw new Error(message); };
const allNodes = root => [root, ...Array.from(root.childNodes || []).flatMap(allNodes)];
const ids = ['voice', 'mixed', 'role', 'span', 'terms', 'partial-terms'];
const notices = ids.map(id => document.getElementById(id));
const originalNodes = notices.map(allNodes);
const voice = notices[0];
const sourceMarkup = voice.innerHTML;
const controls = [voice.querySelector('button'), notices[1].querySelector('a'),
                  notices[2].querySelector('[role="link"]'), notices[3].querySelector('.settings'),
                  notices[4].querySelector('a'), notices[5].querySelector('a')];
const attributes = controls.map(control => control.getAttributeNames().map(name => [name, control.getAttribute(name)]));
const originals = ['code', 'editable'].map(id => document.getElementById(id).textContent);
const ssh = document.getElementById('ssh');
const sshNodes = allNodes(ssh);
const path = document.getElementById('ssh-path');
const pathMarkup = path.outerHTML;
let clicks = 0;
controls.forEach(control => control.addEventListener('click', event => { event.preventDefault(); clicks++; }));
document.addEventListener('DOMContentLoaded', async () => {
  const result = document.getElementById('icon-repair-result');
  try {
    await tick();
    const check = () => notices.forEach((notice, index) => {
      ensure(notice.textContent === (index < 4 ? voiceExpected : termsExpected), ids[index] + ': wording incorrect');
      const current = allNodes(notice);
      ensure(current.length === originalNodes[index].length &&
             current.every((node, nodeIndex) => node === originalNodes[index][nodeIndex]), ids[index] + ': nodes replaced');
      ensure(controls[index].isConnected, ids[index] + ': action removed');
      ensure(JSON.stringify(controls[index].getAttributeNames().map(name => [name, controls[index].getAttribute(name)])) ===
             JSON.stringify(attributes[index]), ids[index] + ': action attributes modified');
    });
    check();
    const checkSSH = () => {
      ensure(ssh.textContent === '~/.ssh/config 中暂无主机，请在上方输入。', 'split SSH notice incorrect');
      ensure(path.outerHTML === pathMarkup, 'SSH path formatting changed');
      ensure(allNodes(ssh).every((node, index) => node === sshNodes[index]), 'SSH nodes replaced');
    };
    checkSSH();
    ssh.lastChild.textContent = ' yet. Type one above.';
    await tick();
    checkSSH();
    ['code', 'editable'].forEach((id, index) => ensure(document.getElementById(id).textContent === originals[index], id + ': protected text translated'));
    ensure(document.getElementById('unrelated').textContent === 'later.', 'generic suffix translated');
    ensure(document.getElementById('unknown').textContent.endsWith('tomorrow.'), 'unreviewed notice rewritten');
    voice.firstChild.textContent = 'Powered by Gemini Live · You can change this in ';
    controls[0].firstChild.firstChild.textContent = 'Settings';
    voice.lastChild.textContent = ' later.';
    notices[4].firstChild.firstChild.textContent = 'By using this app, you agree to its ';
    await tick();
    check();
    const added = document.createElement('div');
    added.innerHTML = sourceMarkup;
    document.body.appendChild(added);
    await tick();
    ensure(added.textContent === voiceExpected && added.querySelector('button'), 'new notice not translated');
    controls.forEach(control => control.click());
    ensure(clicks === controls.length, 'action handlers changed');
    check();
    result.textContent = JSON.stringify({ok: true, checks: 'split notices, mixed labels, links, spans, actions, nodes, updates, protected text'});
  } catch (error) {
    result.textContent = JSON.stringify({ok: false, error: error.message});
  }
});
"""


@unittest.skipUnless(BROWSER, 'Chrome or Edge is required for the isolated DOM test')
class InlineNoticeTests(unittest.TestCase):
    def test_inline_notices_preserve_links_actions_and_updates(self):
        run_dom_check(self, FIXTURES, CHECKS)

    def test_remote_control_copy_button_survives_translation_and_rerenders(self):
        fixtures = """
<div id="remote-settings"><p id="remote"></p><p id="mixed-remote"></p></div>
<pre><code id="protected">Scan the code to open this device in Remote Control, or copy link.</code></pre>
<pre id="icon-repair-result"></pre>
"""
        checks = r"""
const source = 'Scan the code to open this device in Remote Control, or';
const prefix = '扫描二维码，在远程控制中打开此设备，或';
const expected = prefix + '复制链接。';
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const ensure = (condition, message) => { if (!condition) throw Error(message); };
let clicks = 0;
function setup(id, before) {
  const element = document.getElementById(id);
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'cursor-pointer text-primary';
  button.append('copy link');
  button.addEventListener('click', () => { clicks++; });
  // The renderer emits a separate space node before the action.
  element.append(before, ' ', button, '.');
  const nodes = [...element.childNodes];
  const actionText = button.firstChild;
  return {element, button, nodes, actionText};
}
const notices = [setup('remote', source), setup('mixed-remote', prefix)];
function check() {
  for (const {element, button, nodes, actionText} of notices) {
    ensure(element.textContent === expected, 'remote notice: ' + element.textContent);
    ensure(element.childNodes.length === nodes.length &&
      nodes.every((node, i) => element.childNodes[i] === node), 'notice nodes replaced');
    ensure(button.isConnected && button.firstChild === actionText, 'copy action replaced');
    ensure(button.type === 'button' && button.className === 'cursor-pointer text-primary',
      'copy action attributes changed');
  }
  ensure(document.getElementById('protected').textContent === source + ' copy link.',
    'protected example changed');
}
document.addEventListener('DOMContentLoaded', async () => {
  const result = document.getElementById('icon-repair-result');
  try {
    await tick();
    check();
    for (const {nodes, actionText} of notices) {
      nodes[0].textContent = source;
      nodes[1].textContent = ' ';
      actionText.textContent = 'copy link';
      nodes[3].textContent = '.';
    }
    await tick();
    check();
    notices[0].actionText.textContent = 'copy link';
    await tick();
    check();
    const added = notices[0].element.cloneNode(true);
    added.removeAttribute('id');
    added.firstChild.textContent = source;
    added.querySelector('button').firstChild.textContent = 'copy link';
    added.lastChild.textContent = '.';
    document.getElementById('remote-settings').append(added);
    await tick();
    ensure(added.textContent === expected, 'new notice failed to translate');
    notices.forEach(({button}) => button.click());
    ensure(clicks === notices.length, 'copy action handlers changed');
    check();
    result.textContent = JSON.stringify({ok: true});
  } catch (error) {
    result.textContent = JSON.stringify({ok: false, error: error.message});
  }
});
"""
        run_dom_check(self, fixtures, checks)

    def test_ssh_connection_error_keeps_host_code_and_diagnostic_nodes(self):
        fixtures = """
<div data-testid="ssh-connect-dialog">
  <div data-testid="ssh-connect-error">
    <span id="ssh-error-title"></span>
    <span id="ssh-error-detail"><span id="ssh-error-code">CONNECTION_FAILED: </span></span>
  </div>
</div>
<div id="other-error"></div>
<pre id="icon-repair-result"></pre>
"""
        checks = r"""
const get = id => document.getElementById(id);
const title = get('ssh-error-title');
const detail = get('ssh-error-detail');
const code = get('ssh-error-code');
const prefix = document.createTextNode("Couldn't connect to ");
const host = document.createTextNode('asd');
const advice = "Couldn't connect to the SSH host. Check its name, your network and ssh config (e.g. a ProxyCommand), and that ssh to it works in a terminal without a prompt.";
const adviceZh = '无法连接到 SSH 主机。请检查主机名、网络和 SSH 配置（例如 ProxyCommand），并确认能够在终端中无需交互提示直接通过 SSH 连接该主机。';
const octal = '\\262\\273\\326\\252\\265\\300\\325\\342\\321\\371\\265\\304\\326\\367\\273\\372\\241\\243';
const diagnostic = 'ssh exited (exit code 255): ssh: Could not resolve hostname asd: ' + octal;
const message = document.createTextNode(advice + '\n' + diagnostic);
title.append(prefix, host);
detail.append(message);
get('other-error').textContent = diagnostic;
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const ensure = (condition, description) => { if (!condition) throw Error(description); };
function check(expectedHost, expectedMessage) {
  ensure(title.textContent === '无法连接到 ' + expectedHost, title.textContent);
  ensure(detail.textContent === 'CONNECTION_FAILED: ' + expectedMessage, detail.textContent);
  ensure(title.firstChild === prefix && title.lastChild === host, 'title nodes replaced');
  ensure(detail.firstChild === code && detail.lastChild === message, 'detail nodes replaced');
  ensure(code.textContent === 'CONNECTION_FAILED: ', 'error code changed');
  ensure(get('other-error').textContent === diagnostic, 'unrelated diagnostic changed');
}
document.addEventListener('DOMContentLoaded', async () => {
  const result = get('icon-repair-result');
  try {
    await tick();
    check('asd', adviceZh + '\nSSH 已退出（退出代码 255）: ' +
      'ssh：无法解析主机名 asd：不知道这样的主机。');
    prefix.data = "Couldn't connect to ";
    host.data = 'Open';
    message.data = 'ssh exited (exit code 1)\r\nssh: Could not resolve hostname Open: Name or service not known';
    await tick();
    check('Open', 'SSH 已退出（退出代码 1）\r\nssh：无法解析主机名 Open：Name or service not known');
    message.data = 'ssh: Could not resolve hostname 2001:db8::1: ' + '\\377';
    await tick();
    check('Open', 'ssh：无法解析主机名 2001:db8::1：' + '\\377');
    result.textContent = JSON.stringify({ok: true});
  } catch (error) {
    result.textContent = JSON.stringify({ok: false, error: error.message});
  }
});
"""
        run_dom_check(self, fixtures, checks)

    def test_ssh_notice_with_adjacent_text_nodes(self):
        fixtures = """
<div data-testid="ssh-connect-dialog"><p id="notice"></p><p id="user-note"></p></div>
<pre id="icon-repair-result"></pre>
"""
        checks = r"""
const notice = document.getElementById('notice');
const userNote = document.getElementById('user-note');
const original = ['No hosts in ', '~/.ssh/config', ' yet. Type one above.'];
const parts = original.map(value => document.createTextNode(value));
notice.append(...parts);
userNote.append('No hosts in ', '~/.ssh/config', ' yet. Type one below.');
const otherText = userNote.textContent;
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
function check(stage, path = original[1]) {
  if (notice.textContent !== path + ' 中暂无主机，请在上方输入。') throw Error(stage + ': ' + notice.textContent);
  if (notice.childNodes.length !== parts.length || !parts.every((node, i) => notice.childNodes[i] === node))
    throw Error(stage + ': original DOM nodes replaced');
  if (parts[1].data !== path || userNote.textContent !== otherText)
    throw Error(stage + ': path or unrelated text changed');
}
document.addEventListener('DOMContentLoaded', async () => {
  const result = document.getElementById('icon-repair-result');
  try {
    await tick();
    check('initial render');
    parts[2].data = original[2];
    await tick();
    check('suffix rerender');
    parts.forEach((node, i) => { node.data = original[i]; });
    await tick();
    check('full rerender');
    const custom = 'C:\\SSH profiles\\local config';
    parts[1].data = custom;
    await tick();
    check('custom path update', custom);
    parts[2].data = original[2];
    await tick();
    check('custom path with suffix rerender', custom);
    parts[0].data = original[0];
    parts[2].data = original[2];
    await tick();
    check('custom path with full rerender', custom);
    result.textContent = JSON.stringify({ok: true});
  } catch (error) {
    result.textContent = JSON.stringify({ok: false, error: error.message});
  }
});
"""
        run_dom_check(self, fixtures, checks)


if __name__ == '__main__':
    unittest.main()
