// Only in the test map that tools/fall_test.py builds. The script places the player and a bot; the rules tried are the real ones
// from drop.gsc. The crawl over the edge is the game's own, driven by the forward key fall_test.py holds.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;
#using scripts\shared\laststand_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm;
#using scripts\zm\_zm_laststand;
#using scripts\zm\ravine\rounds;

#define OUTSIDE		( 6100, -25, 8 ) // on the ravine floor, short of the drop
#define MOUTH		( 6500, -25, 8 ) // on the top floor of the drop
#define CRAWL_LIMIT	25000 // ms to get over the edge: play.py reads "TEST ready" some seconds late

#namespace fall_test;

function main()
{
	callback::on_spawned( &run );
}

function run()
{
	if ( self IsTestClient() || IsDefined( level.fall_test_running ) )
	{
		return;
	}
	level.fall_test_running = true;
	self endon( "disconnect" );
	level flag::wait_till( "initial_blackscreen_passed" );
	ravine_rounds::open_up_to( "pit" ); // a player in a closed area is killed
	level thread calm();
	self FreezeControls( true );
	wait 2;

	ledges = level.ravine_ledges;
	last = ledges.size - 1;
	edge = ledges[ 0 ].origin[ 0 ] + ledges[ 0 ].radius;
	gate = GetEnt( "arena_entrance", "targetname" );
	if ( !IsDefined( gate ) )
	{
		result( "entrance_exists", false, "" );
		IPrintLnBold( "TEST done" );
		return;
	}
	shut = gate.origin[ 2 ];
	result( "entrance_closed_at_start", !level flag::get( "descent_done" ), "" );

	self place( OUTSIDE, 0 );
	wait 0.6;
	result( "wallrun_off_outside", !IS_TRUE( self.ravine_wallrun ), "" );
	result( "spawns_on_outside", level flag::get( "spawn_zombies" ), "" );
	self place( MOUTH, 0 );
	wait 0.6;
	result( "wallrun_on_inside", IS_TRUE( self.ravine_wallrun ), "" );
	result( "spawns_off_solo_in_drop", !level flag::get( "spawn_zombies" ), "" );

	// Solo: into the crack below the first ledge.
	falls = self.ravine_falls;
	self place( ( ledges[ 1 ].origin[ 0 ], ledges[ 1 ].origin[ 1 ], -600 ), 0 );
	wait 0.2;
	result( "solo_fall", self.ravine_falls == falls + 1 && self.health <= 2 && !self laststand::player_is_in_laststand()
		&& Abs( self.origin[ 2 ] ) < 40 && self.origin[ 0 ] < edge, "health " + self.health + spot_of( self ) );

	// Standing on the second ledge without having touched the first.
	self.health = self.maxhealth;
	falls = self.ravine_falls;
	self place( ledges[ 2 ].origin + ( 0, 0, 8 ), 0 );
	wait 0.3;
	result( "skipped_ledge_is_a_fall", self.ravine_falls == falls + 1 && self.ravine_ledge == 0 && Abs( self.origin[ 2 ] ) < 40,
		"ledge " + self.ravine_ledge + spot_of( self ) );
	self place( OUTSIDE, 0 );

	bot = join_bot();
	if ( !IsDefined( bot ) )
	{
		result( "bot_joins", false, "no second player, the co-op cases were not run" );
		IPrintLnBold( "TEST done" );
		return;
	}
	result( "bot_joins", true, "players " + GetPlayers().size );
	level flag::clear( "solo_game" ); // a game that starts with two never sets it; this one started with one

	bot place( OUTSIDE + ( 0, 60, 0 ), 0 );
	self.health = self.maxhealth;
	self place( ( ledges[ 1 ].origin[ 0 ], ledges[ 1 ].origin[ 1 ], -600 ), 0 );
	wait 0.5;
	result( "coop_fall_downs", self laststand::player_is_in_laststand() && Abs( self.origin[ 0 ] - ( edge - 75 ) ) < 15
		&& Abs( self.origin[ 2 ] ) < 30, "edge " + Int( edge ) + spot_of( self ) );

	// The crawl: forward is pressed by fall_test.py from here on.
	health = self.health;
	bleedout = GetDvarFloat( "player_lastStandBleedoutTime" );
	self SetPlayerAngles( ( 0, 0, 0 ) );
	self FreezeControls( false );
	IPrintLnBold( "TEST ready" );
	began = GetTime();
	start_at = self.origin;
	while ( Distance2D( self.origin, start_at ) < 5 && GetTime() - began < CRAWL_LIMIT )
	{
		self SetPlayerAngles( ( 0, 0, 0 ) );
		WAIT_SERVER_FRAME;
	}
	start_at = self.origin;
	wait 1;
	IPrintLnBold( "TEST crawl speed " + Int( Distance2D( self.origin, start_at ) ) + " units a second, bleed-out " + bleedout + " s" );
	while ( self.origin[ 2 ] > -40 && GetTime() - began < CRAWL_LIMIT )
	{
		self SetPlayerAngles( ( 0, 0, 0 ) );
		WAIT_SERVER_FRAME;
	}
	crawled = self.origin[ 2 ] <= -40;
	result( "downed_crawls_over_edge", crawled, "after " + ( GetTime() - began ) + " ms" + spot_of( self ) );
	if ( !crawled ) // so the rest can still be tried
	{
		self place( ( edge + 60, ledges[ 0 ].origin[ 1 ], 8 ), 0 );
	}
	began = GetTime();
	while ( Abs( self.origin[ 2 ] - ledges[ last ].origin[ 2 ] ) > 30 && GetTime() - began < 6000 )
	{
		WAIT_SERVER_FRAME;
	}
	self FreezeControls( true );
	wait 0.5;
	result( "downed_lands_on_last_ledge", self laststand::player_is_in_laststand() && self.health >= health && on_bottom( self ),
		"health " + self.health + " was " + health + spot_of( self ) );
	result( "entrance_waits_for_the_one_up_top", !level flag::get( "descent_done" ) && gate.origin[ 2 ] == shut, "" );

	// The bot comes down, as if it had run the walls.
	bot.ravine_ledge = last;
	bot place( self.origin + ( 40, 0, 0 ), 180 );
	wait 0.6;
	result( "spawns_off_both_in_drop", !level flag::get( "spawn_zombies" ), "" );
	result( "entrance_opens_with_one_downed", level flag::get( "descent_done" ), "" );
	wait 2;
	result( "entrance_slid_open", gate.origin[ 2 ] < shut - 250, "moved " + Int( shut - gate.origin[ 2 ] ) );
	can = false;
	for ( i = 0; i < 60 && !can; i++ ) // steps closer and looks at the one on the ground, as a player would
	{
		if ( i % 20 == 0 )
		{
			bot place( self.origin + ( 40 - i, 0, 2 ), 180 );
		}
		bot SetPlayerAngles( VectorToAngles( self.origin - bot GetEye() ) );
		WAIT_SERVER_FRAME;
		can = bot zm_laststand::can_revive( self );
	}
	apart = Distance( bot.origin, self.origin );
	IPrintLnBold( "TEST revive sign at " + ( IsDefined( self.revivetrigger ) ? self.revivetrigger.origin : "nowhere" ) + ", bot at " + bot.origin
		+ " touching " + bot IsTouching( self.revivetrigger ) + " facing " + bot laststand::is_facing( self )
		+ " sees " + SightTracePassed( bot.origin + ( 0, 0, 50 ), self.origin + ( 0, 0, 30 ), false, undefined )
		+ " downed itself " + bot laststand::player_is_in_laststand() );
	self zm_laststand::auto_revive( bot );
	wait 1.5;
	result( "revived_on_last_ledge", can && !self laststand::player_is_in_laststand() && self.ravine_ledge == last
		&& on_bottom( self ), "bot could revive " + can + " from " + Int( apart ) + ", now downed " + self laststand::player_is_in_laststand() + " ledge " + self.ravine_ledge
		+ " " + self.sessionstate + spot_of( self ) );

	// Downed on a ledge in the middle.
	bot.ravine_ledge = 2;
	bot place( ledges[ 2 ].origin + ( 0, 0, 8 ), 0 );
	wait 0.5;
	IPrintLnBold( "TEST before the bot goes down: player downed " + self laststand::player_is_in_laststand() + ", health " + self.health );
	bot DisableInvulnerability();
	bot DoDamage( bot.health + 1000, bot.origin );
	wait 0.6;
	result( "downed_on_middle_ledge_goes_down", bot laststand::player_is_in_laststand() && bot.ravine_ledge == last
		&& on_bottom( bot ), spot_of( bot ) );
	// Downed in the crack under the last ledge.
	bot place( ( ledges[ last ].origin[ 0 ] + 350, ledges[ last ].origin[ 1 ], ledges[ last ].origin[ 2 ] - 100 ), 0 );
	wait 0.5;
	result( "downed_in_crack_put_on_ledge", bot laststand::player_is_in_laststand() && on_bottom( bot ), spot_of( bot ) );
	bot zm_laststand::auto_revive( self );
	wait 1;

	bot place( OUTSIDE, 0 );
	wait 1;
	result( "entrance_stays_open", level flag::get( "descent_done" ) && gate.origin[ 2 ] < shut - 250, "" );
	result( "spawns_on_again", level flag::get( "spawn_zombies" ), "bot " + bot.sessionstate + " downed "
		+ bot laststand::player_is_in_laststand() + spot_of( bot ) );
	IPrintLnBold( "TEST done" );
}

// Zombies would get in the way of every case.
function calm()
{
	while ( true )
	{
		foreach ( player in GetPlayers() )
		{
			player.ignoreme = true;
		}
		WAIT_SERVER_FRAME;
	}
}

function nothing()
{
}

// Joining a running game makes a spectator, so it is spawned the way the dead are at the next round.
function join_bot()
{
	// It stands where it is put: no walking about, no shooting.
	level.botUpdate = &nothing;
	level.botPreCombat = &nothing;
	level.botCombat = &nothing;
	level.botPostCombat = &nothing;
	level.botIdle = &nothing;
	bot = AddTestClient();
	if ( !IsDefined( bot ) )
	{
		return undefined;
	}
	bot.pers[ "isBot" ] = true;
	for ( i = 0; i < 10; i++ )
	{
		wait 1;
		if ( bot.sessionstate == "playing" && IsDefined( bot.ravine_ledge ) )
		{
			return bot;
		}
		if ( !IsDefined( bot.spectator_respawn ) )
		{
			bot.spectator_respawn = struct::get_array( "initial_spawn_points", "targetname" )[ 1 ];
		}
		bot thread zm::spectator_respawn_player();
	}
	return undefined;
}

function place( spot, yaw )
{
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( spot );
	self SetPlayerAngles( ( 0, yaw, 0 ) );
}

function on_bottom( player )
{
	bottom = level.ravine_ledges[ level.ravine_ledges.size - 1 ];
	return Abs( player.origin[ 2 ] - bottom.origin[ 2 ] ) < 30 && Abs( player.origin[ 0 ] - bottom.origin[ 0 ] ) <= bottom.radius + 16;
}

function spot_of( player )
{
	return " at " + Int( player.origin[ 0 ] ) + " " + Int( player.origin[ 1 ] ) + " " + Int( player.origin[ 2 ] );
}

function result( name, passed, more )
{
	word = "FAIL";
	if ( passed )
	{
		word = "PASS";
	}
	IPrintLnBold( "TEST case " + name + " " + word + " " + more );
	wait 0.05;
}
