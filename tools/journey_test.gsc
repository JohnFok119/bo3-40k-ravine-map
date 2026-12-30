// Only in the test map that tools/journey_test.py builds. A player and a bot try what ties the map together: where the dead come
// back, the teleporter, every shop, the hall without zombies, and the boss door with two players.
// Shops are bought the game's own way: the player stands in front of them while journey_test.py holds the Use key.
#using scripts\codescripts\struct;
#using scripts\shared\ai\zombie_utility;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;
#using scripts\shared\laststand_shared;

#insert scripts\shared\shared.gsh;
#insert scripts\zm\_zm_utility.gsh;

#using scripts\zm\_zm;
#using scripts\zm\_zm_laststand;
#using scripts\zm\_zm_score;
#using scripts\zm\_zm_weapons;
#using scripts\zm\_zm_zonemgr;

#using scripts\zm\ravine\fall_test;
#using scripts\zm\ravine\rounds;

#define SHOP_WAIT		12000 // ms in front of a shop before it counts as not working
#define HALL_FLOOR		-1800

#namespace journey_test;

function main()
{
	callback::on_spawned( &run );
}

function run()
{
	if ( self IsTestClient() || IsDefined( level.journey_test_running ) )
	{
		return;
	}
	level.journey_test_running = true;
	self endon( "disconnect" );
	level flag::wait_till( "initial_blackscreen_passed" );
	self EnableInvulnerability();
	self AllowJump( false );
	self SetMoveSpeedScale( 0 );
	ravine_rounds::open_up_to( "hall" );
	level.perk_purchase_limit = 20;
	wait 1;

	bot = fall_test::join_bot();
	fall_test::result( "bot_joins", IsDefined( bot ), "" );
	if ( !IsDefined( bot ) )
	{
		IPrintLnBold( "TEST done" );
		return;
	}
	level flag::clear( "solo_game" );
	bot EnableInvulnerability();

	foreach ( area in Array( "landing", "cliff", "pit", "arena", "hall" ) )
	{
		self comes_back_in( bot, area );
	}
	self teleporter( bot );

	bot fall_test::place( ( 2820, 0, HALL_FLOOR + 8 ), 180 ); // keeps the zombies coming, just outside the hall
	level thread watch_hall();
	IPrintLnBold( "TEST ready" );
	self shops();
	fall_test::result( "no_zombie_in_the_hall", level.journey_inside == 0, "most at once " + level.journey_inside + ", outside " + level.journey_outside );

	self boss_door( bot );
	IPrintLnBold( "TEST done" );
}

function area_of( player )
{
	zone = player zm_zonemgr::get_player_zone();
	return ( IsDefined( zone ) ? zone : "none" );
}

// The bot dies for good while this player is in the area, and comes back the way the dead do at the next round.
function comes_back_in( bot, area )
{
	foreach ( spot in struct::get_array( "ravine_jump", "targetname" ) )
	{
		if ( spot.script_noteworthy == area )
		{
			self fall_test::place( spot.origin, 0 );
		}
	}
	bot fall_test::place( ( 600, 0, 8 ), 0 );
	wait 0.3;
	bot DisableInvulnerability();
	began = GetTime();
	while ( bot.sessionstate == "playing" && GetTime() - began < 12000 )
	{
		if ( !( bot laststand::player_is_in_laststand() ) ) // whoever has just come back cannot be hurt for a moment
		{
			bot DoDamage( bot.health + 1000, bot.origin );
		}
		bot.bleedout_time = 0;
		wait 0.25;
	}
	dead = ( bot.sessionstate != "playing" );
	if ( dead )
	{
		if ( !IsDefined( bot.spectator_respawn ) )
		{
			bot.spectator_respawn = struct::get_array( "initial_spawn_points", "targetname" )[ 1 ];
		}
		bot thread zm::spectator_respawn_player();
	}
	began = GetTime();
	while ( bot.sessionstate != "playing" && GetTime() - began < 3000 )
	{
		WAIT_SERVER_FRAME;
	}
	WAIT_SERVER_FRAME;
	bot EnableInvulnerability();
	fall_test::result( "comes_back_in_" + area, dead && bot.sessionstate == "playing" && area_of( bot ) == area + "_zone",
		"died " + dead + ", now " + bot.sessionstate + " in " + area_of( bot ) + fall_test::spot_of( bot ) );
}

function teleporter( bot )
{
	pads = struct::get_array( "ravine_pad", "targetname" );
	first = pads[ 0 ];
	second = pads[ 1 ];
	self fall_test::place( first.origin + ( 0, 0, 8 ), 0 );
	wait 1;
	fall_test::result( "pad_waits", Distance( self.origin, first.origin ) < 80, fall_test::spot_of( self ) );
	wait 1.8;
	fall_test::result( "pad_takes_you", Distance( self.origin, second.origin ) < 80, fall_test::spot_of( self ) );
	wait 3;
	fall_test::result( "pad_does_not_bounce", Distance( self.origin, second.origin ) < 80, fall_test::spot_of( self ) );
	self fall_test::place( second.origin + ( 0, 150, 8 ), 0 );
	wait 0.5;
	self fall_test::place( second.origin + ( 0, 0, 8 ), 0 );
	wait 2.8;
	fall_test::result( "pad_takes_you_back", Distance( self.origin, first.origin ) < 80, fall_test::spot_of( self ) );
	self fall_test::place( first.origin + ( 0, 150, 8 ), 0 );
	wait 0.5;
	// Both at once. The stock game downs players whose middles are within 18 units.
	bot FreezeControls( true );
	self fall_test::place( first.origin + ( 0, 20, 8 ), 0 );
	bot fall_test::place( first.origin + ( 0, -20, 8 ), 0 );
	wait 2.8;
	apart = Distance2D( self.origin, bot.origin );
	fall_test::result( "pad_takes_two_side_by_side", apart > 30 && Distance( self.origin, second.origin ) < 80 && Distance( bot.origin, second.origin ) < 80,
		"apart " + Int( apart ) );
	bot FreezeControls( false );
}

function watch_hall()
{
	level endon( "boss_started" );
	level.journey_inside = 0;
	level.journey_outside = 0;
	while ( true )
	{
		inside = 0;
		outside = 0;
		foreach ( zombie in zombie_utility::get_round_enemy_array() )
		{
			if ( IsAlive( zombie ) && zombie.origin[ 2 ] < HALL_FLOOR + 200 )
			{
				if ( zombie.origin[ 0 ] < 2290 )
				{
					inside++;
				}
				else
				{
					outside++;
				}
			}
		}
		level.journey_inside = Int( Max( inside, level.journey_inside ) );
		level.journey_outside = Int( Max( outside, level.journey_outside ) );
		wait 0.2;
	}
}

// ------------------------------------------------------------------------------------------------- shops

function shops()
{
	foreach ( trig in GetEntArray( "zombie_vending", "targetname" ) )
	{
		perk = trig.script_noteworthy;
		if ( !IsDefined( perk ) || perk == "specialty_weapupgrade" )
		{
			continue;
		}
		where = ( trig.origin[ 2 ] < -1000 ? "hall" : "ravine" );
		if ( self HasPerk( perk ) )
		{
			self notify( perk + "_stop" ); // sold in both places: the stock way to lose it
			wait 0.5;
		}
		paid = self buy_at( trig.origin, 55 );
		wait 3.5;
		fall_test::result( where + "_" + perk, paid > 0 && self HasPerk( perk ), "cost " + paid );
	}

	weapon = GetWeapon( "ar_standard" );
	self zm_weapons::weapon_give( weapon );
	self SwitchToWeapon( weapon );
	wait 1.5;
	foreach ( trig in level.pack_a_punch.triggers )
	{
		before = self.score;
		paid = self buy_at( trig.origin, 55 );
		began = GetTime();
		while ( GetTime() - began < 12000 && !zm_weapons::is_weapon_upgraded( self GetCurrentWeapon() ) )
		{
			wait 0.2; // the Use key takes it out as well
		}
		fall_test::result( "pack_a_punch", paid > 0 && zm_weapons::is_weapon_upgraded( self GetCurrentWeapon() ),
			"cost " + paid + ", now " + self GetCurrentWeapon().name );
	}

	table = GetEnt( "ravine_ammo", "targetname" );
	weapon = self GetCurrentWeapon();
	self SetWeaponAmmoStock( weapon, 0 );
	paid = self buy_at( table.origin, 55 );
	fall_test::result( "ammo_table", paid > 0 && self GetWeaponAmmoStock( weapon ) > 0, "cost " + paid + ", spare rounds " + self GetWeaponAmmoStock( weapon ) );
	wait 1;
	fall_test::result( "ammo_table_a_second_later", self GetWeaponAmmoStock( weapon ) > 0, "spare rounds " + self GetWeaponAmmoStock( weapon ) );

	foreach ( gun in struct::get_array( "weapon_upgrade", "targetname" ) )
	{
		paid = self buy_at( gun.origin, 20 ); // its trigger is only some 10 deep
		wait 1;
		fall_test::result( "wall_gun_" + gun.zombie_weapon_upgrade, paid > 0 && self HasWeapon( GetWeapon( gun.zombie_weapon_upgrade ) ), "cost " + paid );
	}
	chest = level.chests[ level.chest_index ];
	paid = self buy_at( chest.origin, 55 );
	fall_test::result( "magic_box", paid > 0, "cost " + paid + fall_test::spot_of( chest ) );
	wait 1;
}

// Stands in front of it, on the side with more room, looks at it and waits for the Use key to do its work. What it cost.
function buy_at( spot, away )
{
	while ( IS_DRINKING( self.is_drinking ) )
	{
		WAIT_SERVER_FRAME;
	}
	floor = ( spot[ 2 ] < -1000 ? HALL_FLOOR : 0 );
	best = undefined;
	most = 0;
	for ( yaw = 0; yaw < 360; yaw += 90 )
	{
		way = AnglesToForward( ( 0, yaw, 0 ) );
		from = ( spot[ 0 ], spot[ 1 ], floor + 60 );
		room = Distance( from + way * 60, BulletTrace( from + way * 60, from + way * 400, false, undefined )[ "position" ] );
		// Behind the wall there is room as well, but no floor.
		if ( room > most && IsDefined( GetClosestPointOnNavMesh( ( spot[ 0 ], spot[ 1 ], floor ) + way * away, 30 ) ) )
		{
			most = room;
			best = way;
		}
	}
	if ( !IsDefined( best ) )
	{
		return 0;
	}
	self zm_score::add_to_player_score( 20000 );
	gun = self GetCurrentWeapon();
	self SetWeaponAmmoClip( gun, gun.clipSize ); // the Use key reloads as well
	stand = ( spot[ 0 ], spot[ 1 ], floor ) + best * away;
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( stand + ( 0, 0, 4 ) );
	before = self.score;
	began = GetTime();
	while ( self.score >= before && GetTime() - began < SHOP_WAIT )
	{
		self SetPlayerAngles( VectorToAngles( ( spot[ 0 ], spot[ 1 ], floor + 50 ) - self GetEye() ) );
		before = Int( Max( before, self.score ) );
		WAIT_SERVER_FRAME;
	}
	return before - self.score;
}

// ------------------------------------------------------------------------------------------------- the boss door

function boss_door( bot )
{
	circle = struct::get( "ready_circle", "targetname" );
	if ( bot laststand::player_is_in_laststand() )
	{
		bot zm_laststand::auto_revive( self );
		wait 1;
	}
	bot EnableInvulnerability();
	self fall_test::place( circle.origin + ( 0, 0, 8 ), 180 );
	wait 7;
	fall_test::result( "door_waits_for_the_other", !level flag::get( "boss_started" ), "" );
	bot fall_test::place( circle.origin + ( 0, 50, 8 ), 180 );
	bot FreezeControls( true );
	wait 3;
	fall_test::result( "door_takes_five_seconds", !level flag::get( "boss_started" ), "" );
	wait 3;
	fall_test::result( "door_opens_for_both", level flag::get( "boss_started" ), "bot " + bot.sessionstate + fall_test::spot_of( bot ) );
	if ( !level flag::get( "boss_started" ) )
	{
		return;
	}
	wait 5;
	fall_test::result( "no_new_zombies", !level flag::get( "spawn_zombies" ), "" );
	self fall_test::place( ( -500, 0, -2092 ), 180 );
	wait 6;
	fall_test::result( "door_stays_open_for_the_other", !level flag::get( "boss_door_locked" ), "" );
	bot fall_test::place( ( -500, 80, -2092 ), 180 );
	wait 1.5; // the door is closing: back up into the hall
	bot fall_test::place( ( 900, 0, HALL_FLOOR + 8 ), 180 );
	wait 9;
	fall_test::result( "door_opens_again_for_one_who_ran_back", !level flag::get( "boss_door_locked" ), "" );
	bot fall_test::place( ( -500, 80, -2092 ), 180 );
	wait 6;
	fall_test::result( "door_locks_behind_both", level flag::get( "boss_door_locked" ), "" );
	self comes_back_in( bot, "boss" );
}
