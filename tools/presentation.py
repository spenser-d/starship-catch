"""Editable GB Studio presentation event builders for Starship Catch.

No file writes or plugin calls happen on import. The integrator supplies scenes,
actors, palettes and frame metadata, then embeds these native event lists.
"""
from common import iff as compare, replay_events, E, V, uid, num, var, setv, mathv, inp, wait, hide, transition

from build_panels import PANEL

BANANA_COUNT = 12


def loop_condition(condition, body):
    return E('EVENT_LOOP_WHILE', {'condition': condition}, true=body)


def release_gate(buttons=('a', 'b', 'start')):
    """Consume held menu/pause buttons; never apply them to the next state."""
    return [setv('input_latch', 1), loop_condition(var('input_latch'), [
        inp(list(buttons), [setv('input_latch', 1)], [setv('input_latch', 0)]), wait(1)])]


def panel(name):
    """Native window draws once and acknowledges through the panel variable."""
    body = [wait(1)]
    if name in ('pause', 'report', 'deck', 'advance'):
        body.insert(0, compare('cursor_cue','==',1,[sound('cursor'),setv('cursor_cue',0)]))
    return [setv('panel_new',1), setv('panel',PANEL[name]),loop_condition(var('panel'),body)]


def overlay_hide():
    return E('EVENT_OVERLAY_HIDE')


def sound(name, key=None):
    args = {'type': uid('sound-' + name), 'priority': 'medium', 'wait': False}
    if key is None:
        return E('EVENT_SOUND_PLAY_EFFECT', args)
    # Added cues have named IDs to keep the generated IDs of existing
    # scripts stable. Mirrored scenes receive their normal copy-specific IDs.
    return {'id': uid('cue-' + key), 'command': 'EVENT_SOUND_PLAY_EFFECT', 'args': args}


def text_settings():
    return E('EVENT_TEXT_SET_ANIMATION_SPEED', {'speedIn': -3, 'speedOut': -3,
        'speed': 0, 'allowFastForward': True})


def title_script():
    from title_art import ROW_Y
    from common import pos, show
    selector=uid('selector')
    instructions = panel('help1') + [transition('title')]
    deck = panel('deck') + [compare('choice','==',0,[transition('title')]),transition('flight')]
    # Native EVENT_MENU accepts only A. This small editable selector accepts
    # Start too, with one selection per directional press.
    redraw = [compare('choice','==',index+1,[pos(selector,15,y)])
              for index,y in enumerate(ROW_Y)]
    navigate = [compare('input_latch', '==', 0, [
        inp(['up'], [sound('cursor', 'up'), mathv('choice', '({choice}+1)%3+1'), setv('input_latch', 1)] + redraw,
            [inp(['down'], [sound('cursor', 'down'), mathv('choice', '{choice}%3+1'), setv('input_latch', 1)] + redraw)])]),
        inp(['up', 'down'], [], [setv('input_latch', 0)]),
        inp(['b'], [setv('choice',4),setv('phase',1)]),
        inp(['select'], [setv('choice',3),setv('phase',1)]),
        inp(['a', 'start'], [setv('phase', 1)]), wait(1)]
    return [setv('phase', 0), replay_events(lambda: setv('streak', 0)), overlay_hide(), text_settings(), hide('player'),
            setv('entry_pending', 0), setv('choice', 1), setv('input_latch', 0), show(selector), sound('signal', 'title')] + redraw + release_gate() + [
            loop_condition({'type': 'eq', 'valueA': var('phase'), 'valueB': num(0)}, navigate),
            hide(selector),E('EVENT_SCRIPT_UNLOCK'),
            compare('choice','==',4,instructions),
            compare('choice','==',3,deck),
            compare('choice', '==', 2, [setv('mode', 1)], [setv('mode', 0)]),
            *panel('standard'),E('EVENT_RNG_SEED'),
            E('EVENT_SET_VALUE',{'variable':V['tower_side'],'value':{'type':'rnd','value':num(2)}}),
            setv('entry_pending', 1), setv('phase', 1), sound('orbit', 'launch'), transition('intro_orbit',1)]


def hud_init():
    # The same instruments remain on screen through entry and live flight.
    return [text_settings(), overlay_hide(), setv('hud_tick', -1)]


def hud_update():
    # Native C updates window-map digit cells without the VM text pipeline.
    return []


def pause():
    return [setv('phase',6),setv('cursor_cue',0)] + panel('pause') + [
            compare('choice','==',2,[setv('streak',0),transition('flight')]),
            compare('choice','==',3,[transition('title')]),
            overlay_hide()] + release_gate() + [setv('hud_tick',-1),setv('phase',2)]


def banana_burst(count=BANANA_COUNT):
    """Start the native 120-frame particle update; keep UI scripts lightweight."""
    assert count == 12
    return [setv('timer', 0),setv('phase',7),loop_condition(
        {'type':'eq','valueA':var('phase'),'valueB':num(7)},[wait(1)])]


def native_animation(phase):
    # The native renderer owns the clock until it returns to phase 3.
    return [setv('timer',0),setv('phase',phase),
            loop_condition({'type':'eq','valueA':var('phase'),'valueB':num(phase)},[wait(1)])]


def results(caught=False):
    if not caught:
        return [hide('exhaust'),setv('streak',0),setv('phase',5)] + panel('miss') + [
            compare('choice','==',1,[transition('flight')],[transition('title')])]
    perfect = (panel('perfect') + [wait(10),sound('perfect'),
               compare('temp','==',1,panel('bananas') + banana_burst())] + panel('perfect_ready'))
    ordinary = panel('secured') + [wait(10)] + panel('ready')
    return [wait(12),sound('secured'),compare('score','==',1000,perfect,ordinary),
            setv('phase',5),setv('cursor_cue',0),
            compare('streak','<',999,[mathv('streak','{streak}+1')])] + panel('report') + [
            compare('choice','==',1,panel('advance') + [compare('choice','==',0,[transition('title')]),transition('flight')]),
            compare('choice','==',2,[setv('streak',0),transition('flight')]),
            transition('title')]


if __name__ == '__main__':
    import json
    builders = (title_script, hud_init, hud_update, pause, results)
    print(json.dumps({fn.__name__: fn() for fn in builders}, indent=2))
