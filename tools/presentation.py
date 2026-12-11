"""Editable GB Studio presentation event builders for Starship Catch.

No file writes or plugin calls happen on import. The integrator supplies scenes,
actors, palettes and frame metadata, then embeds these native event lists.
"""
from common import E, V, IDS, uid, num, var, setv, mathv, inp, wait, hide, text, transition

BANANA_COUNT = 12
FAILURE_REASONS = {
    1: 'TOWER STRIKE', 2: 'TOO FAST', 3: 'MISSED ALIGNMENT',
    4: 'EARLY CLOSURE', 5: 'LATE CLOSURE', 6: 'MISSED THE TOWER',
    7: 'OUT OF BOUNDS',
}
FAILURE_TIPS = {
    1: 'STOP AT THE ARMS',
    2: 'SLOW DOWN WITH A',
    3: 'CENTER AIM EARLY',
    4: 'LET GO OF B',
    5: 'LINE UP SOONER',
    6: 'FOLLOW AIM',
    7: 'STAY NEAR CENTER',
}


def compare(name, op, value, yes, no=None):
    kinds = {'==': 'eq', '!=': 'ne', '<': 'lt', '<=': 'lte', '>': 'gt', '>=': 'gte'}
    other = var(value) if isinstance(value, str) else num(value)
    return E('EVENT_IF', {'condition': {'type': kinds[op], 'valueA': var(name), 'valueB': other}},
             true=yes, false=no or [])


def loop_condition(condition, body):
    return E('EVENT_LOOP_WHILE', {'condition': condition}, true=body)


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
    instructions = [text([
        'L/R: STEER\nLET GO TO BRAKE\nHOLD A: SLOW FALL',
        'CENTER AIM MARKER\nIN THE BLUE GATE\nARMS AUTO-CLOSE',
        'BAR: FUEL RESERVE\nSTART AT 10% FUEL\nSAVE A FULL BLOCK',
        'DOWN ARROW: SPEED\nGOLD: HIGH SPEED\nBLUE: GENTLE',
        'HARD: CATCH AT 30\nOR SLOWER\nB: FORCE ARMS SHUT',
        'AIM FOR THE ARMS\nSTOP SIDE DRIFT\nPERFECT = BANANAS!']),
        transition('title')]
    # Native EVENT_MENU accepts only A. This small editable selector accepts
    # Start too, with one selection per directional press.
    redraw = [compare('choice','==',index+1,[pos(selector,15,y)])
              for index,y in enumerate(ROW_Y)]
    navigate = [compare('input_latch', '==', 0, [
        inp(['up'], [sound('cursor', 'up'), mathv('choice', '({choice}+1)%3+1'), setv('input_latch', 1)] + redraw,
            [inp(['down'], [sound('cursor', 'down'), mathv('choice', '{choice}%3+1'), setv('input_latch', 1)] + redraw)])]),
        inp(['up', 'down'], [], [setv('input_latch', 0)]),
        inp(['a', 'start'], [setv('phase', 1)]), wait(1)]
    return [setv('phase', 0), overlay_hide(), text_settings(), hide('player'),
            setv('entry_pending', 0), setv('choice', 1), setv('input_latch', 0), show(selector), sound('signal', 'title')] + redraw + release_gate() + [
            loop_condition({'type': 'eq', 'valueA': var('phase'), 'valueB': num(0)}, navigate),
            compare('choice', '==', 3, instructions),
            compare('choice', '==', 2, [setv('mode', 1)], [setv('mode', 0)]),
            E('EVENT_RNG_SEED'),
            E('EVENT_SET_VALUE',{'variable':V['tower_side'],'value':{'type':'rnd','value':num(2)}}),
            setv('entry_pending', 1), setv('phase', 1), sound('orbit', 'launch'), transition('intro_orbit',1)]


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
    # The bottom caption is painted into the close-up. Wait for the swing
    # and two vapor trails before the existing celebration or results gate.
    tick={'id':uid('settle-wait'),'command':'EVENT_WAIT',
          'args':{'units':'frames','frames':num(1)}}
    panel={'id':uid('settle-panel'),'command':'EVENT_OVERLAY_SHOW',
           'args':{'color':'black','x':0,'y':15}}
    return [overlay_hide(),sound('secured'),setv('timer',0),setv('phase',9),
            loop_condition({'type':'eq','valueA':var('phase'),'valueB':num(9)},[tick]),panel]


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


def score_breakdown():
    # Raw points avoid rounding each component separately.
    return E('EVENT_TEXT', {'text': '\n'.join([
        'CAUGHT ' + value('score_percent') + '%',
        'BEST   ' + value('best_percent') + '%',
        'AIM      %D3' + value('align_score') + '/400',
        'SOFTNESS %D3' + value('soft_score') + '/400',
        'FUEL     %D3' + value('fuel_score') + '/200',
        'A: CONTINUE']), 'minHeight': 8, 'maxHeight': 8, 'textHeight': 6})


def results():
    failure = [sound('miss'),
               overlay(15), draw('CATCH FAILED\nCHECK YOUR APPROACH\nTRY AGAIN')]
    for reason, label in FAILURE_REASONS.items():
        failure.append(compare('reason', '==', reason,
            [draw('CATCH FAILED\n' + label + '\nTRY AGAIN')]))
    perfect = [draw('PERFECT CATCH!\n100% / GO BANANAS!\nSHIP SECURED'), sound('perfect')] + banana_burst()
    best_line = 'BEST ' + value('best_percent') + '%  A: NEXT'
    failure_summary = [text('CATCH FAILED\nCHECK YOUR AIM\n' + best_line)]
    for reason, label in reversed(list(FAILURE_REASONS.items())):
        failure_summary = [compare('reason', '==', reason,
            [text(label + '\n' + FAILURE_TIPS[reason] + '\n' + best_line)], failure_summary)]
    return [hide('exhaust'), text_settings(),
            compare('outcome', '==', 1, _secure_animation() + [
                compare('score', '==', 1000, perfect)] + catch_results_gate(), failure),
            setv('phase', 5), wait(15),
            compare('mode', '==', 1, [mathv('best_percent', '{best_hard}/10')],
                    [mathv('best_percent', '{best_normal}/10')]),
            mathv('score_percent', '{score}/10'), overlay_hide(),
            compare('outcome', '==', 1,
                [score_breakdown()], failure_summary),
            menu('choice', ['RETRY', 'MAIN MENU']),
            compare('choice', '==', 1, [transition('flight')], [transition('title')])]


if __name__ == '__main__':
    import json
    builders = (title_script, hud_init, hud_update, pause, results)
    print(json.dumps({fn.__name__: fn() for fn in builders}, indent=2))
