# =============================================================================
# Copyright (C) 2019 Ryan Holmes
#
# This file is part of pyfa.
#
# pyfa is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# pyfa is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with pyfa.  If not, see <http://www.gnu.org/licenses/>.
# =============================================================================

from enum import IntEnum,unique
from typing import NamedTuple


@unique
class FittingSlot(IntEnum):
    """
    Contains slots for ship fittings
    """
    # These are self-explanatory
    LOW = 1
    MED = 2
    HIGH = 3
    RIG = 4
    SUBSYSTEM = 5
    # not a real slot, need for pyfa display rack separation
    MODE = 6
    # system effects. They are projected "modules" and pyfa assumes all modules
    # have a slot. In this case, make one up.
    SYSTEM = 7
    # used for citadel services
    SERVICE = 8
    # fighter 'slots'. Just easier to put them here...
    F_LIGHT = 10
    F_SUPPORT = 11
    F_HEAVY = 12
    # fighter 'slots' (for structures)
    FS_LIGHT = 13
    FS_SUPPORT = 14
    FS_HEAVY = 15


@unique
class ImplantLocation(IntEnum):
    """
    Contains location of the implant
    """
    FIT = 0
    CHARACTER = 1


@unique
class CalcType(IntEnum):
    """
    Contains location of the calculation
    """
    LOCAL = 0
    PROJECTED = 1
    COMMAND = 2


@unique
class FittingModuleState(IntEnum):
    """
    Contains the state of a fitting module
    """
    OFFLINE = -1
    ONLINE = 0
    ACTIVE = 1
    OVERHEATED = 2


@unique
class FittingHardpoint(IntEnum):
    """
    Contains the types of a fitting hardpoint
    """
    NONE = 0
    MISSILE = 1
    TURRET = 2


@unique
class SpoolType(IntEnum):
    # Spool and cycle scale are different in case if max spool amount cannot
    # be divided by spool step without remainder
    SPOOL_SCALE = 0  # [0..1]
    CYCLE_SCALE = 1  # [0..1]
    TIME = 2  # Expressed via time in seconds since spool up started
    CYCLES = 3  # Expressed in amount of cycles since spool up started


@unique
class FitSystemSecurity(IntEnum):
    HISEC = 0
    LOWSEC = 1
    NULLSEC = 2
    WSPACE = 3


@unique
class Operator(IntEnum):
    PREASSIGN = 0
    PREINCREASE = 1
    MULTIPLY = 2
    POSTINCREASE = 3
    FORCE = 4


class SynchronizerSet(NamedTuple):
    # Type IDs of the synchronizer rigs of the set
    rigTypeIDs: frozenset
    # ID of the attribute marking modules of the set (it is what they add to the rig)
    moduleAttrID: int
    # ID of the rig attribute which accumulates values added by modules of the set
    rigAttrID: int


# Synchronizer rig sets: ID of the effect modules of a set use to count towards its rig -> set info
SYNCHRONIZER_SETS = {
    # rigSetAmarrNavyBonusModAddSetRigGroup: Small, Medium, Large Imperial Navy Synchronizer
    # rigSetAmarrNavyModule on modules, rigSetAmarrNavyBonus on rigs
    12963: SynchronizerSet(rigTypeIDs=frozenset((96130, 96131, 96132)), moduleAttrID=6312, rigAttrID=6316),
    # rigSetCaldariNavyBonusModAddSetRigGroup: Small, Medium, Large Caldari Navy Synchronizer
    # rigSetCaldariNavyModule on modules, rigSetCaldariNavyBonus on rigs
    12964: SynchronizerSet(rigTypeIDs=frozenset((96139, 96144, 96145)), moduleAttrID=6313, rigAttrID=6317),
    # rigSetGallenteNavyBonusModAddSetRigGroup: Small, Medium, Large Federation Navy Synchronizer
    # rigSetGallenteNavyModule on modules, rigSetGallenteNavyBonus on rigs
    12965: SynchronizerSet(rigTypeIDs=frozenset((95809, 96128, 96129)), moduleAttrID=6314, rigAttrID=6318),
    # rigSetMinmatarFleetBonusModAddSetRigGroup: Small, Medium, Large Republic Fleet Synchronizer
    # rigSetMinmatarFleetModule on modules, rigSetMinmatarFleetBonus on rigs
    12966: SynchronizerSet(rigTypeIDs=frozenset((96136, 96137, 96138)), moduleAttrID=6315, rigAttrID=6319),
    # rigSetDarkBloodBonusModAddSetRigGroup: Small, Medium, Large Dark Blood Synchronizer
    # rigSetDarkBloodModule on modules, rigSetDarkBloodBonus on rigs
    12989: SynchronizerSet(rigTypeIDs=frozenset((96541, 96559, 96564)), moduleAttrID=6372, rigAttrID=6377),
    # rigSetTrueSanshaBonusModAddSetRigGroup: Small, Medium, Large True Sansha Synchronizer
    # rigSetTrueSanshaModule on modules, rigSetTrueSanshaBonus on rigs
    12990: SynchronizerSet(rigTypeIDs=frozenset((96587, 96594, 96595)), moduleAttrID=6373, rigAttrID=6378),
    # rigSetDreadGuristasBonusModAddSetRigGroup: Small, Medium, Large Dread Guristas Synchronizer
    # rigSetDreadGuristasModule on modules, rigSetDreadGuristasBonus on rigs
    12991: SynchronizerSet(rigTypeIDs=frozenset((96696, 96719, 96720)), moduleAttrID=6374, rigAttrID=6379),
    # rigSetShadowSerpentisBonusModAddSetRigGroup: Small, Medium, Large Shadow Serpentis Synchronizer
    # rigSetShadowSerpentisModule on modules, rigSetShadowSerpentisBonus on rigs
    12992: SynchronizerSet(rigTypeIDs=frozenset((96625, 96640, 96641)), moduleAttrID=6375, rigAttrID=6380),
    # rigSetDominationBonusModAddSetRigGroup: Small, Medium, Large Domination Synchronizer
    # rigSetDominationAngelModule on modules, rigSetDominationAngelBonus on rigs
    12993: SynchronizerSet(rigTypeIDs=frozenset((96723, 96725, 96726)), moduleAttrID=6376, rigAttrID=6381),
    # cryostormSetModuleModAddSetRigGroup: Medium, Large, Kattar's Modified Medium, Large Cryonic Synchronizer
    # cryostormSetModule on modules, rigSetCryostormBonus on rigs
    13082: SynchronizerSet(rigTypeIDs=frozenset((98723, 98724, 98725, 98726)), moduleAttrID=6539, rigAttrID=6540)}
