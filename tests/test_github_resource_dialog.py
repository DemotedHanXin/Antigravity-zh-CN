"""Exercise the adjacent text nodes used by the GitHub resource picker."""
import unittest

from test_app_dictionary import document, entry
from test_icon_repair import BROWSER, run_dom_check
from test_localization import PATCHER


FIXTURES = '<div id="dialog"></div><pre id="icon-repair-result"></pre>'

SETUP = """
const dialog = document.getElementById('dialog');
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
function label(prefix, suffix, parent = dialog, provider = 'GitHub') {
  const el = document.createElement('span');
  const parts = [prefix, provider, suffix].map(value => document.createTextNode(value));
  el.append(...parts);
  parent.append(el);
  return {el, parts};
}
function check({el, parts}, expected) {
  if (el.textContent !== expected) throw Error(el.textContent + ' !== ' + expected);
  if (el.childNodes.length !== parts.length ||
      !parts.every((part, index) => el.childNodes[index] === part)) {
    throw Error('a text node was replaced');
  }
}
const title = label('Add ', ' resources');
const message = label('Connect your account to browse ', '.');
"""


def checks(body):
    return SETUP + """
document.addEventListener('DOMContentLoaded', async () => {
  const result = document.getElementById('icon-repair-result');
  try {
""" + body + """
    result.textContent = JSON.stringify({ok: true});
  } catch (error) {
    result.textContent = JSON.stringify({ok: false, error: error.message});
  }
});
"""


@unittest.skipUnless(BROWSER, 'Chrome or Edge is required for the isolated DOM test')
class GitHubResourceDialogTests(unittest.TestCase):
    def test_drive_dialog_with_english_and_partly_translated_provider(self):
        run_dom_check(self, FIXTURES, checks("""
    const driveTitle = label('Add ', ' resources', dialog, 'Google Drive');
    const driveMessage = label('Connect your account to browse ', '.', dialog, 'Google Drive');
    const mixedTitle = label('添加 ', ' resources', dialog, 'Google 云端硬盘');
    const mixedMessage = label('Connect your account to browse ', '.', dialog, 'Google 云端硬盘');
    const sample = document.createElement('code');
    dialog.append(sample);
    const codeTitle = label('Add ', ' resources', sample, 'Google Drive');
    const expectedTitle = '添加 Google 云端硬盘资源';
    const expectedMessage = '连接您的账号以浏览 Google 云端硬盘。';
    const verify = () => {
      check(driveTitle, expectedTitle);
      check(driveMessage, expectedMessage);
      check(mixedTitle, expectedTitle);
      check(mixedMessage, expectedMessage);
      for (const item of [driveTitle, driveMessage, mixedTitle, mixedMessage]) {
        if (item.parts[1].data !== 'Google 云端硬盘') throw Error('provider node lost its label');
      }
      check(codeTitle, 'Add Google Drive resources');
    };
    await tick();
    verify();
    driveTitle.parts[2].data = ' resources';
    driveMessage.parts[0].data = 'Connect your account to browse ';
    mixedTitle.parts[0].data = 'Add ';
    mixedMessage.parts[2].data = '.';
    await tick();
    verify();
    driveTitle.parts[1].data = 'Google Drive';
    driveMessage.parts[1].data = 'Google Drive';
    await tick();
    verify();
    const reopened = label('Add ', ' resources', dialog, 'Google Drive');
    await tick();
    check(reopened, expectedTitle);
"""))

    def test_split_title_and_prompt_on_initial_render_and_updates(self):
        run_dom_check(self, FIXTURES, checks("""
    await tick();
    const expectedTitle = '添加 GitHub 资源';
    const expectedMessage = '连接您的账号以浏览 GitHub。';
    check(title, expectedTitle);
    check(message, expectedMessage);

    // React can update one string without replacing the provider or its siblings.
    title.parts[2].data = ' resources';
    message.parts[2].data = '.';
    await tick();
    check(title, expectedTitle);
    check(message, expectedMessage);
    title.parts[0].data = 'Add ';
    message.parts[0].data = 'Connect your account to browse ';
    await tick();
    check(title, expectedTitle);
    check(message, expectedMessage);
    if (title.parts[1].data !== 'GitHub' || message.parts[1].data !== 'GitHub') {
      throw Error('provider moved out of its original node');
    }

    const mixed = label('添加 ', ' resources');
    const reopened = label('Connect your account to browse ', '.');
    const sample = document.createElement('code');
    dialog.append(sample);
    const codeTitle = label('Add ', ' resources', sample);
    await tick();
    check(mixed, expectedTitle);
    check(reopened, expectedMessage);
    check(codeTitle, 'Add GitHub resources');
"""))

    def test_custom_and_disabled_dialog_entries(self):
        injection, _ = PATCHER.build_injections(document(
            entry('Add GitHub resources', '从 GitHub 添加资源'),
            entry('Connect your account to browse GitHub.', enabled=False),
        ))
        run_dom_check(self, FIXTURES, checks("""
    await tick();
    check(title, '从 GitHub 添加资源');
    check(message, 'Connect your account to browse GitHub.');
    const reopened = label('Add ', ' resources');
    await tick();
    check(reopened, '从 GitHub 添加资源');
"""), injection=injection)
