"""Keep inline swarm commands, permission links, and code examples intact."""
import unittest

from test_icon_repair import BROWSER, run_dom_check
from test_localization import PATCHER


FIXTURES = r"""
<button id="badge" data-mode="Swarm"><span aria-hidden="true">🐝</span> <span>Swarm</span></button>
<p id="hint">Open this pane from a conversation to see its swarm. Swarms started there appear here automatically; start one with <code id="command" data-command="/swarm">/swarm</code>.</p>
<p id="second">Swarms started there appear here automatically; start one with <code>/swarm</code>.</p>
<p id="current">Swarms started in this conversation appear here automatically, with their board, members and @mention graph. Start one with <code>/swarm</code>.</p>
<p id="permissions">This project was created for the Swarm automation. Also includes <a id="global" href="#global-permissions" data-action="global">Global Permissions</a> when working in this project. <a id="more" href="https://example.test/permissions?ref=swarm" target="_blank" rel="noopener">Learn more.</a></p>
<p id="mixed">This project was created for the Swarm automation. 还包括 <a href="#mixed">全局权限</a> when working in this project. <a href="#more">了解更多</a>.</p>
<p id="legacy">此项目为智能体集群自动化任务而创建。还包括 <a href="#legacy">全局权限</a> （当在此项目中工作时）。</p>
<p id="only">Also includes <button role="link" data-action="global-only">Global permissions</button> when working in this project.</p>
<p id="unknown">Swarms started there appear here automatically; start one with <code>/other</code>.</p>
<pre><code id="sample">// Greet a user by name
const greet = (name: string) => { return `Hello, ${name}!`; }; // Swarm /swarm Code Preview</code></pre>
<div contenteditable="true" id="editable">Swarm</div>
<input id="input" value="/swarm">
<span id="path">C:\Users\ALIENWARE\Downloads</span>
<kbd id="shortcut">Ctrl + Alt + ]</kbd>
<pre id="icon-repair-result"></pre>
"""

CHECKS = r"""
const get = id => document.getElementById(id);
const ensure = (condition, message) => { if (!condition) throw new Error(message); };
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const allNodes = root => [root, ...Array.from(root.childNodes || []).flatMap(allNodes)];
const ids = ['hint', 'second', 'current', 'permissions', 'mixed', 'legacy', 'only'];
const notices = ids.map(get);
const originalNodes = notices.map(allNodes);
const prefix = get('permissions').firstChild;
const hintPrefix = get('hint').firstChild;
const hintSuffix = get('hint').lastChild;
const sourceHint = get('hint').innerHTML;
const command = get('command');
const commandMarkup = command.outerHTML;
const controls = notices.flatMap(notice => Array.from(notice.querySelectorAll('a, button')));
const attributes = controls.map(control => control.getAttributeNames().map(name => [name, control.getAttribute(name)]));
const sample = get('sample').textContent;
const unknown = get('unknown').textContent;
let clicks = 0;
controls.forEach(control => control.addEventListener('click', event => { event.preventDefault(); clicks++; }));
document.addEventListener('DOMContentLoaded', async () => {
  const result = get('icon-repair-result');
  try {
    await tick();
    const permissionText = '此项目为智能体集群自动化任务而创建。在此项目中工作时，全局权限仍然适用。';
    const hintText = '从对话中打开此面板，即可查看该对话的智能体集群。在对话中启动的集群会自动显示在此处；使用 /swarm 即可启动集群。';
    const check = () => {
      ensure(get('hint').textContent === hintText, 'full inline command notice incorrect');
      ensure(get('second').textContent === '在对话中启动的集群会自动显示在此处；使用 /swarm 即可启动集群。', 'split command notice incorrect');
      ensure(get('current').textContent === '在此对话中启动的智能体集群会自动显示在此处，包括协作看板、成员和 @提及关系图。使用 /swarm 即可启动集群。', 'current conversation notice incorrect');
      ensure(get('permissions').textContent.trim() === permissionText + '了解更多。', 'permission notice or help link incorrect: ' + get('permissions').textContent);
      ensure(get('mixed').textContent.trim() === permissionText + '了解更多.', 'mixed permission notice incorrect: ' + get('mixed').textContent);
      ensure(get('legacy').textContent === permissionText, 'legacy mixed wording incorrect');
      ensure(get('only').textContent === '在此项目中工作时，全局权限仍然适用。', 'standalone permission notice incorrect');
      ensure(get('command') === command && command.outerHTML === commandMarkup, 'command element changed');
      notices.forEach((notice, index) => {
        const after = allNodes(notice);
        ensure(after.length === originalNodes[index].length && after.every((node, nodeIndex) => node === originalNodes[index][nodeIndex]), ids[index] + ': nodes replaced');
      });
      controls.forEach((control, index) => ensure(control.isConnected &&
        JSON.stringify(control.getAttributeNames().map(name => [name, control.getAttribute(name)])) === JSON.stringify(attributes[index]), 'permission action or URL modified'));
    };
    check();
    ensure(get('badge').textContent === '🐝 智能体集群' && get('badge').dataset.mode === 'Swarm', 'badge value modified');
    ensure(get('sample').textContent === sample && get('editable').textContent === 'Swarm', 'code or editable content translated');
    ensure(get('unknown').textContent === unknown, 'unknown code notice modified');
    ensure(get('input').value === '/swarm' && get('shortcut').textContent === 'Ctrl + Alt + ]' &&
           get('path').textContent === 'C:\\Users\\ALIENWARE\\Downloads', 'input, shortcut, or path modified');
    hintPrefix.textContent = 'Open this pane from a conversation to see its swarm. Swarms started there appear here automatically; start one with ';
    hintSuffix.textContent = '.';
    prefix.textContent = 'This project was created for the Swarm automation. 还包括 ';
    get('global').firstChild.textContent = 'Global Permissions';
    get('more').firstChild.textContent = 'Learn more.';
    await tick();
    check();
    const added = document.createElement('p');
    added.innerHTML = sourceHint;
    document.body.appendChild(added);
    await tick();
    ensure(added.textContent === hintText && added.querySelector('code').textContent === '/swarm', 'new hint not translated');
    controls.forEach(control => control.click());
    ensure(clicks === controls.length, 'link handlers changed');
    result.textContent = JSON.stringify({ok: true, checks: 'swarm notices, mixed permissions, commands, links, updates, nodes, protected content'});
  } catch (error) {
    result.textContent = JSON.stringify({ok: false, error: error.message});
  }
});
"""


@unittest.skipUnless(BROWSER, 'Chrome or Edge is required for the isolated DOM test')
class SwarmLocalizationTests(unittest.TestCase):
    def test_inline_commands_and_permission_links_survive_translation_and_updates(self):
        run_dom_check(self, FIXTURES, CHECKS)

    def test_plugin_frame_receives_and_refreshes_its_own_empty_state(self):
        fixtures = """
<title>Swarm</title>
<section id="empty" data-testid="swarm-empty-state">
  <h2 id="empty-title">No swarm in this conversation</h2>
  <p id="empty-body"></p>
  <p class="empty-hint"><span></span>Watching for a swarm</p>
</section>
<pre id="icon-repair-result"></pre>
"""
        electron_stub = """
const hooks = {};
const session = {defaultSession: {}};
const app = {on: (name, fn) => { hooks[name] = fn; }};
const frame = {url: 'plugin://test/', executeJavaScript: async script => {
  Function('location', script)({protocol: 'plugin:'});
}};
const require = () => ({app, session, webFrameMain: {fromId: () => frame}});
"""
        checks = """
document.addEventListener('DOMContentLoaded', async () => {
  const result = document.getElementById('icon-repair-result');
  try {
    const contents = {session: session.defaultSession, getType: () => 'browserView', on: app.on};
    hooks['web-contents-created']({}, contents);
    const title = document.getElementById('empty-title');
    const load = () => hooks['did-frame-finish-load']({}, false, 1, 2);
    frame.url = 'https://example.test/';
    load();
    if (title.textContent !== 'No swarm in this conversation') throw Error('unrelated frame changed');
    frame.url = 'plugin://test/';
    load();
    const body = document.getElementById('empty-body');
    body.innerHTML = 'Open this pane from a conversation to see its swarm. Swarms started there appear here automatically; start one with <code>/swarm</code>.';
    const code = body.querySelector('code');
    await new Promise(resolve => setTimeout(resolve, 0));
    if (title.textContent !== '此对话中暂无智能体集群' ||
        document.querySelector('.empty-hint').textContent !== '正在等待智能体集群' ||
        body.textContent !== '从对话中打开此面板，即可查看该对话的智能体集群。在对话中启动的集群会自动显示在此处；使用 /swarm 即可启动集群。' ||
        code !== body.querySelector('code')) throw Error('plugin pane or inline command incorrect');
    body.firstChild.data = 'Swarms started in this conversation appear here automatically, with their board, members and @mention graph. Start one with ';
    body.lastChild.data = '.';
    await new Promise(resolve => setTimeout(resolve, 0));
    if (body.textContent !== '在此对话中启动的智能体集群会自动显示在此处，包括协作看板、成员和 @提及关系图。使用 /swarm 即可启动集群。' ||
        body.querySelector('code') !== code) throw Error('current conversation rerender incorrect');
    body.firstChild.data = 'An unknown notice with ';
    body.lastChild.data = '.';
    await new Promise(resolve => setTimeout(resolve, 0));
    if (body.textContent !== 'An unknown notice with /swarm.') throw Error('unknown plugin text changed');
    result.textContent = JSON.stringify({ok: true});
  } catch (error) { result.textContent = JSON.stringify({ok: false, error: error.message}); }
});
"""
        run_dom_check(self, fixtures, checks, electron_stub + PATCHER.SWARM_PANEL_INJECTION)


if __name__ == '__main__':
    unittest.main()
