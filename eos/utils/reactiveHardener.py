# ===============================================================================
# Copyright (C) 2010 Diego Duclos
#
# This file is part of eos.
#
# eos is free software: you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#
# eos is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with eos.  If not, see <http://www.gnu.org/licenses/>.
# ===============================================================================


# Groups of reactive hardeners -> tank layer whose resistances they adapt
REACTIVE_HARDENER_GROUPS = {
    'Armor Resistance Shift Hardener': 'armor',
    'Reactive Shield Hardener': 'shield'}


def applyReactiveHardener(fit, module, layer, **kwargs):
    """
    Simulate cycles of reactive hardener against the damage pattern it is set to adapt to, and
    apply average resistances it ends up with to the ship.

    layer - tank layer whose resistances hardener adapts, 'shield' or 'armor'
    """
    attrs = tuple(
        '{}{}DamageResonance'.format(layer, damageType)
        for damageType in ('Em', 'Thermal', 'Kinetic', 'Explosive'))
    damagePattern = (
        module.reactiveHardenerPatternOverride
        if module.reactiveHardenerPatternOverride is not None
        else fit.damagePattern)

    if damagePattern == 'disable':
        for attr in attrs:
            fit.ship.multiplyItemAttr(
                attr, module.getModifiedItemAttr(attr), stackingPenalties=True, penaltyGroup='preMul', **kwargs)
        return

    # Skip if there is no damage pattern. Example: projected ships or fleet boosters
    if not damagePattern:
        return

    # Populate a tuple with the damage profile modified by current ship resists of the layer
    baseDamageTaken = (
        damagePattern.emAmount * fit.ship.getModifiedItemAttr(attrs[0]),
        damagePattern.thermalAmount * fit.ship.getModifiedItemAttr(attrs[1]),
        damagePattern.kineticAmount * fit.ship.getModifiedItemAttr(attrs[2]),
        damagePattern.explosiveAmount * fit.ship.getModifiedItemAttr(attrs[3]))

    # The attribute is in percent and we want a fraction
    resistanceShiftAmount = module.getModifiedItemAttr('resistanceShiftAmount') / 100
    hardenerResistance = [module.getModifiedItemAttr(attr) for attr in attrs]

    # Simulate hardener cycles until it either stops changing or enters a loop.
    # The number of iterations is limited to prevent an infinite loop if something goes wrong.
    cycleList = []
    loopStart = -20
    for num in range(50):
        # The strange order is to emulate the ingame sorting when different types have taken the same amount of
        # damage. This doesn't take into account stacking penalties. In a few cases fitting a Damage Control causes
        # an inaccurate result.
        damagePattern_tuples = [
            (0, baseDamageTaken[0] * hardenerResistance[0], hardenerResistance[0]),
            (3, baseDamageTaken[3] * hardenerResistance[3], hardenerResistance[3]),
            (2, baseDamageTaken[2] * hardenerResistance[2], hardenerResistance[2]),
            (1, baseDamageTaken[1] * hardenerResistance[1], hardenerResistance[1])]

        # Sort the tuple to drop the highest damage value to the bottom
        sortedDamagePattern_tuples = sorted(damagePattern_tuples, key=lambda damagePattern: damagePattern[1])

        if sortedDamagePattern_tuples[2][1] == 0:
            # One damage type: the top damage type takes from the other three
            # Since the resistances not taking damage will end up going to the type taking damage we just do the
            # whole thing at once.
            change0 = 1 - sortedDamagePattern_tuples[0][2]
            change1 = 1 - sortedDamagePattern_tuples[1][2]
            change2 = 1 - sortedDamagePattern_tuples[2][2]
            change3 = -(change0 + change1 + change2)
        elif sortedDamagePattern_tuples[1][1] == 0:
            # Two damage types: the top two damage types take from the other two
            # Since the resistances not taking damage will end up going equally to the types taking damage we just
            # do the whole thing at once.
            change0 = 1 - sortedDamagePattern_tuples[0][2]
            change1 = 1 - sortedDamagePattern_tuples[1][2]
            change2 = -(change0 + change1) / 2
            change3 = -(change0 + change1) / 2
        else:
            # Three or four damage types: the top two damage types take from the other two
            change0 = min(resistanceShiftAmount, 1 - sortedDamagePattern_tuples[0][2])
            change1 = min(resistanceShiftAmount, 1 - sortedDamagePattern_tuples[1][2])
            change2 = -(change0 + change1) / 2
            change3 = -(change0 + change1) / 2

        hardenerResistance[sortedDamagePattern_tuples[0][0]] = sortedDamagePattern_tuples[0][2] + change0
        hardenerResistance[sortedDamagePattern_tuples[1][0]] = sortedDamagePattern_tuples[1][2] + change1
        hardenerResistance[sortedDamagePattern_tuples[2][0]] = sortedDamagePattern_tuples[2][2] + change2
        hardenerResistance[sortedDamagePattern_tuples[3][0]] = sortedDamagePattern_tuples[3][2] + change3

        # See if the current hardener profile has been encountered before, indicating a loop.
        for i, val in enumerate(cycleList):
            tolerance = 1e-06
            if (
                abs(hardenerResistance[0] - val[0]) <= tolerance and
                abs(hardenerResistance[1] - val[1]) <= tolerance and
                abs(hardenerResistance[2] - val[2]) <= tolerance and
                abs(hardenerResistance[3] - val[3]) <= tolerance
            ):
                loopStart = i
                break
        if loopStart >= 0:
            break

        cycleList.append(list(hardenerResistance))

    # Average the profiles in the hardener loop, or the last 20 if it didn't find a loop.
    loopCycles = cycleList[loopStart:]
    numCycles = len(loopCycles)
    average = [0, 0, 0, 0]
    for cycle in loopCycles:
        for i in range(4):
            average[i] += cycle[i]

    for i in range(4):
        average[i] = round(average[i] / numCycles, 3)

    # Set the new resistances
    for i, attr in enumerate(attrs):
        module.increaseItemAttr(attr, average[i] - module.getModifiedItemAttr(attr))
        fit.ship.multiplyItemAttr(attr, average[i], stackingPenalties=True, penaltyGroup='preMul', **kwargs)
