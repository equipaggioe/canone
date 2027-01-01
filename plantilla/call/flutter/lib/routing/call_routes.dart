import 'package:go_router/go_router.dart';

import '../data/services/api/api.dart';
import '../ui/call/widgets/call_screen.dart';

/// The paths of the calls.
abstract final class CallRoutes {
  static const _call = '/call';

  /// Where the person calls for [reason], about [subjectId] if it needs one.
  static String call(CallReason reason, [String? subjectId]) =>
      [_call, reason.value, ?subjectId].join('/');
}

/// The routes of the calls, which the router of the app adds to its own.
final callRoutes = [
  GoRoute(
    path: '${CallRoutes._call}/:reason',
    builder: (_, state) => _screen(state),
    routes: [GoRoute(path: ':subject', builder: (_, state) => _screen(state))],
  ),
];

CallScreen _screen(GoRouterState state) => CallScreen(
  reason: CallReason.fromJson(state.pathParameters['reason']),
  subjectId: state.pathParameters['subject'],
);
