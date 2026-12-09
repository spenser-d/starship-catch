"""Editable GB Studio presentation event builders for Starship Catch.

No file writes or plugin calls happen on import. The integrator supplies scenes,
actors, palettes and frame metadata, then embeds these native event lists.
"""
from common import E, V, IDS, uid, num, var, setv, mathv, inp, wait, pos, show, hide, frame, text, transition

BANANA_COUNT = 12
FAILURE_REASONS = {
    1: 'TOWER STRIKE', 2: 'TOO FAST', 3: 'MISSED ALIGNMENT',
    4: 'EARLY CLOSURE', 5: 'LATE CLOSURE', 6: 'MISSED THE TOWER',
    7: 'OUT OF BOUNDS',
}


def compare(name, op, value, yes, no=None):
    kinds = {'==': 'eq', '!=': 'ne', '<': 'lt', '<=': 'lte', '>': 'gt', '>=': 'gte'}
    other = var(value) if isinstance(value, str) else num(value)
    return E('EVENT_IF', {'condition': {'type': kinds[op], 'valueA': var(name), 'valueB': other}},
             true=yes, false=no or [])


def loop_condition(condition, body):
    return E('EVENT_LOOP_WHILE', {'condition': condition}, true=body)


def loop_frames(count, body):
    return [setv('timer', 0), loop_condition(
        {'type': 'lt', 'valueA': var('timer'), 'valueB': num(count)},
        body + [mathv('timer', '{timer}+1'), wait(1)])]


def release_gate(buttons=('a', 'b', 'start')):
    """Consume held menu/pause buttons; never apply them to the next state."""
    return [setv('input_latch', 1), loop_condition(var('input_latch'), [
        inp(list(buttons), [setv('input_latch', 1)], [setv('input_latch', 0)]), wait(1)])]


def draw(s, x=0, y=0, location='overlay'):
    return E('EVENT_TEXT_DRAW', {'text': s, 'x': x, 'y': y, 'location': location})


def value(name):
    return '$' + V[name].zfill(2) + '$'


def overlay(y=15):
    return E('EVENT_OVERLAY_SHOW', {'color': 'black', 'x': 0, 'y': y})


def overlay_hide():
    return E('EVENT_OVERLAY_HIDE')


def menu(name, options):
    args = {'variable': V[name], 'items': len(options), 'layout': 'dialogue',
            'cancelOnLastOption': False, 'cancelOnB': False}
    args.update({'option'+str(i+1): option for i, option in enumerate(options)})
    return E('EVENT_MENU', args)


def beep(pitch=5, duration=0.08):
    return E('EVENT_SOUND_PLAY_EFFECT', {'type': 'beep', 'pitch': pitch,
        'duration': duration, 'wait': False, 'priority': 'medium'})


def text_settings():
    return E('EVENT_TEXT_SET_ANIMATION_SPEED', {'speedIn': -3, 'speedOut': -3,
        'speed': 0, 'allowFastForward': True})


def title_script():
    instructions = [text([
        'L/R: MOVE SIDEWAYS\nRELEASE: STOP DRIFT\nHOLD A: SLOW DOWN',
        '10% RETURN RESERVE\nFALL TOWARD TOWER\nA SLOWS DESCENT',
        'NORMAL: AUTO ARMS\nFOLLOW CATCH PATH\nARMS TRACK DESCENT',
        'HARD: AUTO + B\nB: FORCE ARMS SHUT\nRELEASE: AUTO ARMS',
        'AIM ALONG THE ARMS\nBRAKE BEFORE CATCH\nPERFECT = BANANAS!']),
        transition('title')]
    # Native EVENT_MENU accepts only A. This small editable selector accepts
    # Start too, with one selection per directional press.
    choices = ['NORMAL - AUTO', 'HARD - PRECISE', 'HOW TO FLY']
    redraw = [compare('choice', '==', index + 1, [E('EVENT_TEXT', {'text': '\n'.join(
        ('> ' if index == row else '  ') + label
        for row, label in enumerate(choices)) + '\n\nSTART / A: LAUNCH',
        'closeWhen': 'notModal', 'minHeight': 7, 'maxHeight': 7,
        'showFrame': True, 'clearPrevious': True})])
        for index in range(len(choices))]
    navigate = [compare('input_latch', '==', 0, [
        inp(['up'], [mathv('choice', '({choice}+1)%3+1'), setv('input_latch', 1)] + redraw,
            [inp(['down'], [mathv('choice', '{choice}%3+1'), setv('input_latch', 1)] + redraw)])]),
        inp(['up', 'down'], [], [setv('input_latch', 0)]),
        inp(['a', 'start'], [setv('phase', 1)]), wait(1)]
    return [setv('phase', 0), overlay_hide(), text_settings(), hide('player'),
            setv('entry_pending', 0), setv('choice', 1), setv('input_latch', 0), overlay(11)] + redraw + release_gate() + [
            loop_condition({'type': 'eq', 'valueA': var('phase'), 'valueB': num(0)}, navigate),
            compare('choice', '==', 3, instructions),
            compare('choice', '==', 2, [setv('mode', 1)], [setv('mode', 0)]),
            E('EVENT_RNG_SEED'),
            E('EVENT_SET_VALUE',{'variable':V['tower_side'],'value':{'type':'rnd','value':num(2)}}),
            setv('entry_pending', 1), setv('phase', 1), transition('intro_orbit',1)]


def _intro_hold(frames, animate_exhaust=False):
    body = []
    if animate_exhaust:
        body += [mathv('temp', '({timer}/8)%4'), E('EVENT_ACTOR_SET_FRAME',
            {'actorId': IDS['exhaust'], 'frame': var('temp')})]
    return loop_frames(frames, body)


def intro_ship_script():
    return [setv('phase', 1), hide('player'), overlay_hide(), text_settings(),
            pos('exhaust', 72, 108), show('exhaust'), overlay(15),
            draw('LIVE / RETURN FLIGHT\n10% LANDING RESERVE\nENTRY CAMERA')] + \
            _intro_hold(105, True) + [hide('exhaust'), overlay_hide()] + \
            release_gate() + [transition('flight')]


def intro_tower_script():
    # Retain the editable legacy scene, but omit its camera shot from play.
    return [transition('flight')]


def _hud_text():
    # Spaces deliberately clear the previous value when its digit count shrinks.
    return ('F' + value('fuel_percent') + ' V' + value('speed') + ' D' + value('drift') + '    \n'
            'ALT' + value('altitude') + ' ARM' + value('arm_percent') + '%   \n')


def _hud_draw():
    return compare('mode', '==', 1,
        [draw(_hud_text() + 'B:CLOSE START:PAUSE')],
        [draw(_hud_text() + 'AUTO CATCH / START')])


def hud_init():
    # The same instruments remain on screen through entry and live flight.
    return [text_settings(), overlay_hide(), setv('hud_tick', -1)]


def hud_update():
    # Native C updates window-map digit cells without the VM text pipeline.
    return []


def pause():
    return [setv('phase', 6), overlay_hide(), text_settings()] + release_gate(('start',)) + [
            menu('pause_choice', ['RESUME', 'RETRY', 'MAIN MENU']),
            compare('pause_choice', '==', 2, [transition('flight')]),
            compare('pause_choice', '==', 3, [transition('title')]),
            overlay(15)] + release_gate() + [setv('hud_tick', -1), setv('phase', 2)]


def banana_burst(count=BANANA_COUNT):
    """Start the native 120-frame particle update; keep UI scripts lightweight."""
    assert count == 12
    return [setv('timer', 0),setv('phase',7),loop_condition(
        {'type':'eq','valueA':var('phase'),'valueB':num(7)},[wait(1)])]


def _secure_animation():
    # The secured scene retains the real catch x on a ship actor; the closed
    # foreground arm stays in front of it, with rear structure in the background.
    return [hide('exhaust'), beep(4),
            overlay(15), draw('SHIP SECURED\nENGINES OFF\nCATCH CONFIRMED'), wait(20)]


def catch_results_gate():
    # A held landing burn cannot acknowledge the catch. Consume this press
    # before opening the score dialogue, so it cannot dismiss both screens.
    def panel(*lines):
        # Clear the longer celebration/confirmation wording on each row.
        return draw('\n'.join(line.ljust(18) for line in lines))
    prompt = compare('score', '==', 1000,
        [panel('PERFECT CATCH!', 'SHIP SECURED', 'A: RESULTS')],
        [panel('SHIP SECURED', 'CATCH CONFIRMED', 'A: RESULTS')])
    return [prompt] + release_gate(('a',)) + [
        loop_condition({'type':'eq','valueA':var('input_latch'),'valueB':num(0)},[
            inp(['a'],[setv('input_latch',1)]),wait(1)])] + release_gate(('a',))


def results():
    failure = [E('EVENT_SOUND_PLAY_EFFECT', {'type': 'crash', 'duration': 0.15,
                'priority': 'medium', 'wait': False}),
               overlay(15), draw('CATCH FAILED\nCHECK YOUR APPROACH\nTRY AGAIN')]
    for reason, label in FAILURE_REASONS.items():
        failure.append(compare('reason', '==', reason,
            [draw('CATCH FAILED\n' + label + '\nTRY AGAIN')]))
    perfect = [draw('PERFECT CATCH!\n100% / GO BANANAS!\nSHIP SECURED'), beep(7, 0.15)] + banana_burst()
    score_line = 'SCORE ' + value('score_percent') + '% BEST' + value('best_percent') + '%'
    failure_summary = [text('CATCH FAILED\n' + score_line + '\nA: CONTINUE')]
    for reason, label in reversed(list(FAILURE_REASONS.items())):
        failure_summary = [compare('reason', '==', reason,
            [text(label + '\n' + score_line + '\nA: CONTINUE')], failure_summary)]
    return [hide('exhaust'), text_settings(),
            compare('outcome', '==', 1, _secure_animation() + [
                compare('score', '==', 1000, perfect)] + catch_results_gate(), failure),
            setv('phase', 5), wait(15),
            compare('mode', '==', 1, [mathv('best_percent', '{best_hard}/10')],
                    [mathv('best_percent', '{best_normal}/10')]),
            mathv('score_percent', '{score}/10'), overlay_hide(),
            compare('outcome', '==', 1,
                [text('CAUGHT ' + value('score_percent') + '%\nBEST  ' + value('best_percent') + '%\nA: CONTINUE')],
                failure_summary),
            menu('choice', ['RETRY', 'MAIN MENU']),
            compare('choice', '==', 1, [transition('flight')], [transition('title')])]


if __name__ == '__main__':
    import json
    builders = (title_script, intro_ship_script, intro_tower_script,
                hud_init, hud_update, pause, results)
    print(json.dumps({fn.__name__: fn() for fn in builders}, indent=2))
