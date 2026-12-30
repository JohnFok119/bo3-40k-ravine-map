// Sets players down beside each other. The stock game downs any two standing players whose middles are within 18 units
// (track_players_intersection_tracker in zm/_zm_utility.gsc), so nobody may be put on exactly the spot where another one stands.
#using scripts\shared\callbacks_shared;

#insert scripts\shared\shared.gsh;

#define APART			24	 // from the middle to each of the four places round it, along both axes: a player is 30 wide
#define GRACE_MS		8000 // time to step apart when somebody already stood there

#namespace ravine_apart;

function main()
{
	level.player_intersection_tracker_override = &just_set_down;
	callback::on_spawned( &note );
}

// Where this player goes when all are sent to one spot: each number has a corner of its own.
function corner( origin ) // self = the player
{
	number = self GetEntityNumber() % 4;
	return origin + ( ( number % 2 ? APART : 0 - APART ), ( number >= 2 ? APART : 0 - APART ), 0 );
}

function set_down( origin ) // self = the player
{
	self note();
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( self corner( origin ) + ( 0, 0, 8 ) );
}

function note()
{
	self.ravine_set_down = GetTime();
}

// Asked by the stock script for two players who stand in each other; true lets them be.
function just_set_down( other )
{
	return self recent() || other recent();
}

function recent()
{
	return IsDefined( self.ravine_set_down ) && GetTime() - self.ravine_set_down < GRACE_MS;
}
