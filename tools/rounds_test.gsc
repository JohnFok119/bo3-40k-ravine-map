// Only in the test map that tools/rounds_test.py builds. A player who cannot be hurt stands still in one area after another,
// buys the barriers the stock way, and the script kills each zombie a while after it rose. The rounds, the spawn rules, the
// barriers and the pit gate are the real ones; only the pauses between zombies and rounds are short.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm_score;
#using scripts\zm\_zm_spawner;

#define SPAWN_DELAY		0.3
#define ROUND_DELAY		3
#define LAST_ROUND		10
#define BUY_A_AFTER		3
#define BUY_B_AFTER		6
#define STUCK_AFTER		10000	// ms after rising: a zombie that moved less than STUCK_MOVED since then, and is not at the player
#define STUCK_MOVED		50
#define AT_PLAYER		150
#define KILL_NEAR		200		// killed once this close and risen for KILL_NEAR_AFTER, else KILL_AFTER after rising
#define KILL_NEAR_AFTER	2000
#define KILL_AFTER		12000
#define GIVE_UP			480		// seconds

#namespace rounds_test;

function main()
{
	callback::on_spawned( &run );
}

function run()
{
	self endon( "disconnect" );
	level endon( "rounds_test_done" );
	level flag::wait_till( "initial_blackscreen_passed" );
	self EnableInvulnerability();
	self FreezeControls( true ); // the tool that starts the game holds a key down
	places = Array( __PLACES__ );
	self move_to( places[ 0 ] );

	level.func_get_zombie_spawn_delay = &short_delay;
	level.zombie_vars[ "zombie_spawn_delay" ] = SPAWN_DELAY;
	level.zombie_vars[ "zombie_between_round_time" ] = ROUND_DELAY;

	level.test_total = 0;
	level.test_stuck = 0;
	reset_round();
	zm_spawner::register_zombie_death_event_callback( &on_death );

	log_line( "ready" );
	wait 1;
	log_line( "start power " + level flag::get( "power_on" ) + " machines " + GetEntArray( "zombie_vending", "targetname" ).size
		+ " boxes " + level.chests.size + " barriers " + GetEntArray( "zombie_debris", "targetname" ).size + " " + gate_state() );
	self thread watch_zombies();
	self thread give_up();

	while ( true )
	{
		level waittill( "end_of_round" ); // level.round_number is still the round that ended
		ended = level.round_number;
		level.test_total += level.test_spawned;
		log_line( "round " + ended + " spawned " + level.test_spawned + " killed " + level.test_killed + " front " + level.test_front
			+ " dogs " + level.test_dogs
			+ " behind " + level.test_behind + " wall " + level.test_wall + " walls down " + level.test_down
			+ " closest " + Int( level.test_closest ) + " stuck " + level.test_stuck + " " + gate_state() );
		reset_round();
		wait 0.5;
		if ( ended == BUY_A_AFTER )
		{
			self buy_barrier( "barrier_a" );
			self move_to( places[ 1 ] );
		}
		if ( ended == BUY_B_AFTER )
		{
			self buy_barrier( "barrier_b" );
			self move_to( places[ 2 ] );
		}
		if ( ended >= LAST_ROUND )
		{
			log_line( "after round " + ended + " " + gate_state() );
			finish();
		}
	}
}

function short_delay( n_round )
{
	return SPAWN_DELAY;
}

function log_line( text )
{
	IPrintLnBold( "TEST " + text );
}

function move_to( spot )
{
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( spot );
	self SetPlayerAngles( ( 0, 0, 0 ) );
}

function gate_state()
{
	return "gate " + ( level flag::get( "pit_open" ) ? "open" : "closed" ) + " solids " + GetEntArray( "ravine_pit_gate", "targetname" ).size;
}

// The stock purchase: the trigger is told that this player used it; the stock script takes the points and opens.
function buy_barrier( flag_name )
{
	foreach ( trig in GetEntArray( "zombie_debris", "targetname" ) )
	{
		if ( trig.script_flag == flag_name )
		{
			cost = trig.zombie_cost;
			solids = trig.target;
			self zm_score::add_to_player_score( cost );
			before = self.score;
			trig notify( "trigger", self, true );
			wait 1;
			log_line( "bought " + flag_name + " cost " + cost + " paid " + ( before - self.score ) + " flag " + level flag::get( flag_name )
				+ " solids left " + GetEntArray( solids, "targetname" ).size );
			return;
		}
	}
	log_line( "FAIL no trigger for " + flag_name );
}

function reset_round()
{
	level.test_spawned = 0;
	level.test_dogs = 0;
	level.test_killed = 0;
	level.test_front = 0;
	level.test_behind = 0;
	level.test_wall = 0;
	level.test_down = 0;
	level.test_closest = 100000;
}

function on_death( attacker )
{
	level.test_killed++;
}

function watch_zombies()
{
	self endon( "disconnect" );
	level endon( "rounds_test_done" );
	gate_told = false;
	while ( true )
	{
		if ( !gate_told && level.round_number <= LAST_ROUND && level flag::get( "pit_open" ) )
		{
			gate_told = true;
			log_line( "FAIL gate open during round " + level.round_number );
		}
		foreach ( zombie in GetAiTeamArray( level.zombie_team ) )
		{
			if ( IsAlive( zombie ) )
			{
				self watch_zombie( zombie );
			}
		}
		wait 0.1;
	}
}

function watch_zombie( zombie )
{
	if ( !IsDefined( zombie.test_seen ) )
	{
		zombie.test_seen = true;
		level.test_spawned++;
	}
	if ( IsDefined( zombie.animname ) && zombie.animname == "zombie_dog" )
	{
		self watch_dog( zombie );
		return;
	}
	if ( !IsDefined( zombie.spawn_point ) )
	{
		return;
	}
	if ( !IsDefined( zombie.test_from ) )
	{
		spot = zombie.spawn_point;
		apart = Distance( spot.origin, self.origin );
		if ( apart < level.test_closest )
		{
			level.test_closest = apart;
		}
		if ( IsDefined( spot.script_parameters ) && spot.script_parameters == "wall" )
		{
			zombie.test_from = "wall";
			level.test_wall++;
		}
		else if ( spot.origin[ 0 ] > self.origin[ 0 ] )
		{
			zombie.test_from = "front";
			level.test_front++;
		}
		else
		{
			zombie.test_from = "behind";
			level.test_behind++;
		}
	}
	if ( IS_TRUE( zombie.in_the_ground ) )
	{
		return;
	}
	if ( !IsDefined( zombie.test_rose ) )
	{
		zombie.test_rose = GetTime();
		zombie.test_mark = zombie.origin;
		return;
	}

	age = GetTime() - zombie.test_rose;
	apart = Distance( zombie.origin, self.origin );
	// Down from a shelf: it rose 160 up and is on the ravine floor now.
	if ( zombie.test_from == "wall" && !IsDefined( zombie.test_down ) && zombie.origin[ 2 ] < 40 )
	{
		zombie.test_down = true;
		level.test_down++;
	}
	if ( age >= STUCK_AFTER && !IsDefined( zombie.test_checked ) )
	{
		zombie.test_checked = true;
		if ( Distance( zombie.origin, zombie.test_mark ) < STUCK_MOVED && apart > AT_PLAYER && !IsDefined( zombie.traverseStartNode ) )
		{
			level.test_stuck++;
			log_line( "stuck " + zombie.test_from + " round " + level.round_number + " at " + Int( zombie.origin[ 0 ] ) + " "
				+ Int( zombie.origin[ 1 ] ) + " " + Int( zombie.origin[ 2 ] ) + " from " + Int( zombie.spawn_point.origin[ 0 ] ) + " "
				+ Int( zombie.spawn_point.origin[ 1 ] ) );
		}
	}
	if ( ( age >= KILL_NEAR_AFTER && apart < KILL_NEAR ) || age >= KILL_AFTER )
	{
		zombie DoDamage( zombie.health + 666, zombie.origin, self );
	}
}

// Killed once it has come close; one that does not come within KILL_AFTER is stuck.
function watch_dog( dog )
{
	if ( dog.ignoreme ) // hidden until it is let loose
	{
		return;
	}
	if ( !IsDefined( dog.test_loose ) )
	{
		dog.test_loose = GetTime();
		level.test_dogs++;
	}
	apart = Distance( dog.origin, self.origin );
	late = GetTime() - dog.test_loose >= KILL_AFTER;
	if ( late )
	{
		level.test_stuck++;
		log_line( "stuck dog round " + level.round_number + " at " + dog.origin );
	}
	if ( late || apart < AT_PLAYER )
	{
		level.test_killed++;
		dog DoDamage( dog.health + 666, dog.origin, self );
	}
}

function give_up()
{
	level endon( "rounds_test_done" );
	wait GIVE_UP;
	log_line( "FAIL time up in round " + level.round_number + " spawned " + level.test_spawned + " killed " + level.test_killed + " " + gate_state() );
	finish();
}

function finish()
{
	log_line( "total spawned " + level.test_total + " stuck " + level.test_stuck );
	wait 0.1;
	log_line( "done" );
	level notify( "rounds_test_done" );
}
