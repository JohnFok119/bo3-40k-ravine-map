// Only in the test map that tools/dogs_test.py builds. Dog round 5 starts in the ravine; half way through the player goes down to
// the dark arena and finishes it there; dog round 15 is played wholly in the arena; in round 20 a bot stands in the library
// hall, where no dog can go, so every dog has to come to the player. The player cannot be hurt and stands still,
// the script kills each dog a moment after it has come close. The rounds, spawn rules and soul boxes are the real ones.
#using scripts\shared\ai\zombie_utility;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm;

#using scripts\zm\ravine\arena;
#using scripts\zm\ravine\fall_test;
#using scripts\zm\ravine\rounds;

#define CLOSE			150
#define CLOSE_MS		1500	// a dog lives this long beside the player
#define LATE_MS			20000	// one that has not come close by then did not find the way
#define GO_DOWN_AFTER	2		// dogs killed in the ravine before the player goes down
#define GIVE_UP			360		// seconds
#define STAND_OFF		110

#namespace dogs_test;

function main()
{
	callback::on_spawned( &run );
}

function say( text )
{
	IPrintLnBold( "TEST " + text );
	wait 0.05;
}

function run()
{
	self endon( "disconnect" );
	level endon( "dogs_test_done" );
	if ( self IsTestClient() )
	{
		return;
	}
	level flag::wait_till( "initial_blackscreen_passed" );
	self EnableInvulnerability();
	self FreezeControls( true );
	level.zombie_vars[ "zombie_between_round_time" ] = 3;
	level.test_killed = 0;
	say( "ready" );
	self thread give_up();
	self stand( ( 900, 0, 8 ) );
	self thread look_at_dogs();
	level thread watch_drops();

	self to_round( 5 );
	while ( level.test_killed < GO_DOWN_AFTER || living_dogs().size == 0 )
	{
		self tend_dogs();
	}
	say( "going down with " + living_dogs().size + " dogs alive, " + level.zombie_total + " to come, killed " + level.test_killed );
	ravine_rounds::open_up_to( "arena" );
	self stand( ( 5980, -25, -1792 ) );
	level flag::set( "descent_done" );
	wait 0.5;
	self beside_box();
	say( "down, dogs alive " + living_dogs().size + ", to come " + level.zombie_total );
	self play_round_out( 5 );
	self wait_for_zombies();

	self to_round( 15 );
	self beside_box();
	self play_round_out( 15 );
	self wait_for_zombies();

	ravine_rounds::open_up_to( "hall" );
	bot = fall_test::join_bot();
	say( ( IsDefined( bot ) ? "a bot stands in the hall" : "FAIL no bot" ) );
	bot EnableInvulnerability();
	bot fall_test::place( ( 1900, 0, -1792 ), 0 );
	self to_round( 20 );
	bot fall_test::place( ( 1900, 0, -1792 ), 0 );
	self beside_box();
	self play_round_out( 20 );
	say( "the bot is at " + bot.origin );
	finish();
}

function finish()
{
	say( "done" );
	level notify( "dogs_test_done" );
}

function give_up()
{
	level endon( "dogs_test_done" );
	wait GIVE_UP;
	say( "FAIL time up in round " + level.round_number + " dogs " + living_dogs().size + " to come " + level.zombie_total );
	finish();
}

function stand( spot )
{
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( spot );
}

function beside_box()
{
	box = ravine_arena::box_awake();
	self stand( box.origin + ( STAND_OFF, 0, 8 ) );
}

// Ends the running round, as if it were the one before the wanted one.
function to_round( number )
{
	zm::set_round_number( number - 1 );
	while ( level.round_number != number )
	{
		level.zombie_total = 0;
		foreach ( zombie in zombie_utility::get_round_enemy_array() )
		{
			zombie DoDamage( zombie.health + 666, zombie.origin );
		}
		wait 0.2;
	}
	wait 1;
	level.test_killed = 0;
	say( "round " + level.round_number );
}

function play_round_out( number )
{
	box = ravine_arena::box_awake();
	before = box.kills;
	from = level.test_killed;
	while ( level.round_number == number )
	{
		self tend_dogs();
	}
	say( "round " + number + " over, dogs killed " + level.test_killed + ", here " + ( level.test_killed - from ) + ", box " + box.name
		+ " took " + ( box.kills - before ) + " of " + box.need );
}

function wait_for_zombies()
{
	began = GetTime();
	while ( zombie_utility::get_round_enemy_array().size == 0 && GetTime() - began < 30000 )
	{
		wait 0.2;
	}
	other = zombie_utility::get_round_enemy_array()[ 0 ];
	say( "round " + level.round_number + " dog round " + level flag::get( "dog_round" ) + " first one is a "
		+ ( IsDefined( other ) ? other.animname : "FAIL nobody" ) );
}

// The stock script leaves a max ammo where the last dog of a round fell.
function watch_drops()
{
	level endon( "dogs_test_done" );
	while ( true )
	{
		level waittill( "powerup_dropped", thing );
		wait 0.05;
		say( "dropped " + ( IsDefined( thing ) ? thing.powerup_name : "FAIL nothing" ) + " in round " + level.round_number );
	}
}

function living_dogs()
{
	dogs = [];
	foreach ( dog in GetEntArray( "zombie_dog", "targetname" ) )
	{
		if ( IsAlive( dog ) && !dog.ignoreme ) // until it is let loose it is hidden and nobody can hurt it
		{
			dogs[ dogs.size ] = dog;
		}
	}
	return dogs;
}

function tend_dogs()
{
	foreach ( dog in living_dogs() )
	{
		apart = Distance( dog.origin, self.origin );
		if ( !IsDefined( dog.test_since ) )
		{
			dog.test_since = GetTime();
			say( "dog let loose " + Int( apart ) + " away at " + dog.origin );
		}
		if ( !IsDefined( dog ) || !IsAlive( dog ) )
		{
			continue;
		}
		if ( apart < CLOSE && !IsDefined( dog.test_close ) )
		{
			dog.test_close = GetTime();
		}
		late = !IsDefined( dog.test_close ) && GetTime() - dog.test_since > LATE_MS;
		if ( late )
		{
			say( "FAIL dog did not come, it is at " + dog.origin );
		}
		if ( late || ( IsDefined( dog.test_close ) && GetTime() - dog.test_close > CLOSE_MS ) )
		{
			level.test_killed++;
			dog DoDamage( dog.health + 666, dog.origin, self );
		}
	}
	wait 0.1;
}

function look_at_dogs()
{
	self endon( "disconnect" );
	level endon( "dogs_test_done" );
	while ( true )
	{
		near = ArrayGetClosest( self.origin, living_dogs() );
		if ( IsDefined( near ) )
		{
			want = VectorToAngles( near.origin + ( 0, 0, 25 ) - self GetEye() );
			have = self GetPlayerAngles();
			self SetPlayerAngles( ( have[ 0 ] + AngleClamp180( want[ 0 ] - have[ 0 ] ) * 0.2, have[ 1 ] + AngleClamp180( want[ 1 ] - have[ 1 ] ) * 0.2, 0 ) );
		}
		WAIT_SERVER_FRAME;
	}
}
